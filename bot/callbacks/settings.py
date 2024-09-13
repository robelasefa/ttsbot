import re
from typing import Any, Dict, Match, Optional, cast

from ptb_pagination import InlineKeyboardPaginator
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from utils.constants import FIELD_NOT_PROVIDED
from utils.database import update_tutor_field
from utils.decorators import registration_required, typing
from utils.files import download_essay_text, extract_essay_text
from utils.menu import build_checkbox_menu
from utils.shortcuts import truncate_str
from utils.tutors import get_editable_fields, load_tutor
from utils.validations import format_field_name, get_validator_pattern

END = ConversationHandler.END
(
    SELECTING_SETTINGS,
    BACK_TO_MAIN_MENU,
) = map(chr, range(2))
(
    MANAGE_NOTIFICATIONS,
    EDIT_PROFILE,
    EDIT_PROFILE_RECEIVE,
) = map(chr, range(2, 5))

main_menu = [
    ["🔔 Manage Notifications", "📝 Edit Profile"],
    ["☑ Done"],
]


@registration_required
async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Displays the main settings menu for a registered tutor."""
    message = update.message
    user = message.from_user
    conv_data = context.user_data.setdefault("settings_data", {})

    # Update conversation data with tutor information
    tutor = await load_tutor(user.id)
    conv_data["tutor"] = tutor

    reply_markup = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await message.reply_text("Settings", reply_markup=reply_markup)

    return SELECTING_SETTINGS


@typing
async def manage_notifications(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Presents the notification preference menu for a tutor in settings."""
    message = update.message
    user = message.from_user
    conv_data = context.user_data["settings_data"]
    tutor = conv_data["tutor"]

    text = (
        "Choose the option that suits you best so you "
        "can stay updated on new job opportunities:"
    )
    cbd_state = cast(Dict[str, bool], tutor["notification_preferences"])
    cbd_text = {cbd: format_field_name(cbd) for cbd in cbd_state}

    footer_buttons = [
        InlineKeyboardButton("« Back", callback_data=str(BACK_TO_MAIN_MENU)),
        InlineKeyboardButton("Done", callback_data=f"MANAGE_NOTIFICATIONS done_{user.id}"),
    ]
    reply_markup = build_checkbox_menu(
        cbd_state=cbd_state,
        cbd_text=cbd_text,
        cbd_prefix="MANAGE_NOTIFICATIONS",
        footer_buttons=footer_buttons,
    )
    await message.reply_text(text, reply_markup=reply_markup)

    return MANAGE_NOTIFICATIONS


async def manage_notifications_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[int]:
    """Handles callback button presses for notification preference management."""
    query = update.callback_query
    user = update.effective_user
    chat = update.effective_chat
    conv_data = cast(Dict[str, Any], context.user_data["settings_data"])
    tutor = await load_tutor(user.id)

    _, cbd = query.data.split()

    if conv_data.get("current_cbd_state"):
        notification_preferences = conv_data["current_cbd_state"]
        is_selection_made = True  # User made a selection in this interaction
    else:
        notification_preferences = tutor["notification_preferences"]
        is_selection_made = False  # No selection made yet

    cbd_state = cast(Dict[str, bool], notification_preferences)
    cbd_text = {cbd: format_field_name(cbd) for cbd in cbd_state}

    footer_buttons = [
        InlineKeyboardButton("« Back", callback_data=str(BACK_TO_MAIN_MENU)),
        InlineKeyboardButton("Done", callback_data=f"MANAGE_NOTIFICATIONS done_{user.id}"),
    ]
    get_markup = lambda current_cbd_state: (
        build_checkbox_menu(
            cbd_state=current_cbd_state,
            cbd_text=cbd_text,
            cbd_prefix="MANAGE_NOTIFICATIONS",
            footer_buttons=footer_buttons,
        )
    )

    if cbd.startswith("done"):
        user_id = int(cbd.split("_")[-1])

        # Update preferences only if changes were made
        if (
            is_selection_made
            and conv_data.get("current_cbd_state") != tutor["notification_preferences"]
        ):
            await update_tutor_field(user_id, "notificationPreferences", cbd_state)
            cast(Dict[str, bool], conv_data["current_cbd_state"]).clear()

            await query.delete_message()
            await context.bot.send_message(
                chat_id=chat.id,
                text="✅ Your <b>notification setting</b> has been successfully updated!",
                parse_mode=ParseMode.HTML,
                reply_markup=ReplyKeyboardRemove(),
            )
            return END

        await query.answer("🤷‍♀️ No changes were detected. Try again!", cache_time=10)
    else:
        # Toggle checkbox selection state based on clicked button
        cbd_state[cbd] = not cbd_state[cbd]
        conv_data["current_cbd_state"] = cbd_state

        try:
            await query.edit_message_reply_markup(reply_markup=get_markup(cbd_state))
        except BadRequest as exc:
            # Ignore clicks too fast, but raise other exceptions
            if "Message is not modified" not in exc.message:
                raise exc


@typing
async def edit_profile(update: Update, _: ContextTypes.DEFAULT_TYPE) -> str:
    """Presents a menu for editing a tutor's profile information."""
    message = update.message

    # Get editable fields and format button text
    editable_fields = get_editable_fields()
    field_buttons = [
        InlineKeyboardButton(
            text=f"Edit {format_field_name(field)}",
            callback_data=f"EDIT_PROFILE {field}",
        )
        for field in editable_fields
    ]

    # Pagination logic
    page_size = 5
    page_count, remainder = divmod(len(field_buttons), page_size)
    page_slice = field_buttons[:page_size]
    footer_button = InlineKeyboardButton("« Back", callback_data=str(BACK_TO_MAIN_MENU))

    paginator = InlineKeyboardPaginator(
        page_count + (remainder > 0), data_pattern="edit_profile#{page}"
    )
    for button in page_slice:
        paginator.add_before(button)
    paginator.add_after(footer_button)

    await message.reply_text("Select the field you want to edit:", reply_markup=paginator.markup)
    return EDIT_PROFILE


async def pagination_callback(update: Update, _: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles pagination button presses for the edit profile menu."""
    query = update.callback_query

    await query.answer()
    cbd = query.data.split("#")

    # Extract page and state
    current_page = int(cbd[1])
    current_state = cbd[2] if len(cbd) == 3 else None

    # Get editable fields and format button text
    editable_fields = get_editable_fields()
    field_buttons = [
        InlineKeyboardButton(
            text=f"Edit {format_field_name(field)}",
            callback_data=f"EDIT_PROFILE {field}",
        )
        for field in editable_fields
    ]

    # Pagination logic
    page_size = 5
    page_count, remainder = divmod(len(field_buttons), page_size)

    end_index = (current_page * page_size) if current_page <= page_count else len(field_buttons)
    page_slice = field_buttons[(current_page - 1) * page_size : end_index]
    footer_button = InlineKeyboardButton("« Back", callback_data=str(BACK_TO_MAIN_MENU))

    paginator = InlineKeyboardPaginator(
        page_count + (remainder > 0), current_page, "edit_profile#{page}"
    )
    for button in page_slice:
        paginator.add_before(button)
    paginator.add_after(footer_button)

    # Edit message text with paginated menu
    await query.edit_message_text(
        "Select the field you want to edit:", reply_markup=paginator.markup
    )

    return current_state


async def edit_profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Handles callback button presses to edit a specific tutor profile field."""
    query = update.callback_query
    conv_data = context.user_data["settings_data"]
    tutor = conv_data["tutor"]

    await query.answer()
    _, field = query.data.split()

    # Get current value and truncate essay if it's too long
    current_value = tutor[field]
    if field == "essay":
        current_value = truncate_str(current_value, 30)

    # Format the message text with the field name and current value
    text = (
        f"<b>{format_field_name(field)}</b>: {current_value}\n\n"
        f"Enter your new {format_field_name(field).lower()}:"
    )

    # Determine pagination details
    editable_fields = get_editable_fields()
    field_index = editable_fields.index(field)
    page_size = 5
    previous_page = field_index // page_size + 1
    previous_state = EDIT_PROFILE

    # Create a "Download Essay" button if applicable
    download_essay_button = (
        InlineKeyboardButton("Download Essay", callback_data="DOWNLOAD_ESSAY")
        if field == "essay"
        else None
    )

    # Create a "Back" button for pagination
    back_button = InlineKeyboardButton(
        "« Back", callback_data=f"edit_profile#{previous_page}#{previous_state}"
    )

    # Build the inline keyboard markup with the buttons
    button_column = []
    if download_essay_button:
        button_column.append(download_essay_button)
    button_column.append(back_button)
    reply_markup = InlineKeyboardMarkup.from_column(button_column)

    # Update the message with the formatted text and keyboard
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup)

    conv_data["selected_field"] = field

    return EDIT_PROFILE_RECEIVE


@typing
async def edit_profile_receive(  # pylint: disable=too-many-branches
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[int]:
    """Handles the user's input for updating a specific profile field."""
    message = update.message
    user = message.from_user
    new_value = message.text
    conv_data = context.user_data["settings_data"]
    tutor = conv_data["tutor"]
    selected_field = conv_data["selected_field"]

    # Handle essay separately
    if selected_field == "essay":
        new_essay_text = await extract_essay_text(update, context)
        if not new_essay_text:
            return
        new_value = new_essay_text

    # Handle fields with potential special character replacement (long dash)
    elif selected_field in ("phone_2", "dormitory"):
        new_value = message.text.replace("—", "--")

    # Check if the value has actually changed
    if new_value == tutor[selected_field]:
        text = "No changes were detected. Please make some changes and try again."
        await message.reply_text(text, do_quote=True)
        context.bot.callback_data_cache.clear_callback_data()
        return

    # Validate input format based on field
    pattern = get_validator_pattern(selected_field)
    match = cast(Match[str], re.search(pattern, new_value))
    if not match:
        await message.reply_text("You entered an invalid value. Please try again.", do_quote=True)
        context.bot.callback_data_cache.clear_callback_data()
        return

    # Handle updates for specific fields
    if selected_field == "full_name":
        await update_tutor_field(user.id, "firstName", match.group(1).capitalize())
        await update_tutor_field(user.id, "lastName", match.group(2).capitalize())

    elif selected_field in ("phone_1", "phone_2"):
        phone_index = int(selected_field[-1]) - 1

        if new_value == tutor[f"phone_{2 - phone_index}"]:
            text = (
                "Looks like both phone numbers are identical. Please "
                f"enter a different phone number for Phone {phone_index + 1}."
            )
            await message.reply_text(text, do_quote=True)
            context.bot.callback_data_cache.clear_callback_data()
            return

        new_value = None if new_value == FIELD_NOT_PROVIDED else new_value
        await update_tutor_field(user.id, f"phones.{phone_index}", new_value)

    elif selected_field == "dormitory":
        new_value = None if new_value == FIELD_NOT_PROVIDED else new_value
        await update_tutor_field(user.id, selected_field, new_value)

    elif selected_field in ["tutoring_locations", "tutoring_grade_levels", "tutoring_subjects"]:
        words = selected_field.split("_")
        selected_field = words[0] + "".join(
            word.capitalize() for word in words[1:]
        )  # Convert to camelCase
        new_value_list = [item.strip() for item in new_value.strip().split(",") if item]
        await update_tutor_field(user.id, selected_field, new_value_list)

    elif selected_field == "cgpa":
        await update_tutor_field(user.id, selected_field, float(new_value))

    elif selected_field == "emergency_contact_information":
        if match.group(4) in (tutor["phone_1"], tutor["phone_2"]):
            text = (
                "Looks like the emergency contact phone number matches one of your phone "
                "numbers. Please provide a different phone number for your emergency contact."
            )
            await message.reply_text(text, do_quote=message.build_reply_arguments(match.group(4)))
            context.bot.callback_data_cache.clear_callback_data()
            return

        emergency_contact_info = {
            "firstName": match.group(1).capitalize(),
            "lastName": match.group(2).capitalize(),
            "relation": match.group(3).capitalize(),
            "phone": match.group(4),
        }
        await update_tutor_field(user.id, "emergencyContactInfo", emergency_contact_info)

    else:
        await update_tutor_field(user.id, selected_field, new_value)

    text = (
        f"✅ Your <b>{format_field_name(selected_field).lower()}</b> "
        "has been successfully updated!"
    )
    await message.reply_html(text, reply_markup=ReplyKeyboardRemove())
    context.bot.callback_data_cache.clear_callback_data()

    return END


async def done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles the `Done` callback pressed within the edit profile menu."""
    message = update.message
    conv_data = cast(Dict[str, Any], context.user_data["settings_data"])
    conv_data.clear()

    await message.reply_text(message.text, reply_markup=ReplyKeyboardRemove())
    context.bot.callback_data_cache.clear_callback_data()

    return END


async def back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Handles the `BACK_TO_MAIN_MENU` callback pressed within the edit profile menu."""
    query = update.callback_query
    chat = update.effective_chat

    await query.answer()
    await query.delete_message()

    reply_markup = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await context.bot.send_message(chat.id, text="Settings", reply_markup=reply_markup)

    return SELECTING_SETTINGS


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Handles user cancellation of the edit profile flow."""
    message = update.message
    conv_data = cast(Dict[str, Any], context.user_data["settings_data"])
    conv_data.clear()

    await message.reply_text("Profile editing cancelled.", reply_markup=ReplyKeyboardRemove())

    return END


settings_conv_handler = ConversationHandler(
    entry_points=[CommandHandler("settings", settings)],
    states={
        SELECTING_SETTINGS: [
            MessageHandler(filters.Regex("^🔔 Manage Notifications$"), manage_notifications),
            MessageHandler(filters.Regex("^📝 Edit Profile$"), edit_profile),
            MessageHandler(filters.Regex("^☑ Done$"), done),
        ],
        MANAGE_NOTIFICATIONS: [
            CallbackQueryHandler(manage_notifications_callback, pattern="^MANAGE_NOTIFICATIONS"),
            CallbackQueryHandler(back, pattern=str(BACK_TO_MAIN_MENU)),
        ],
        EDIT_PROFILE: [
            CallbackQueryHandler(edit_profile_callback, pattern="^EDIT_PROFILE"),
            CallbackQueryHandler(pagination_callback, pattern="^edit_profile#[0-9]+$"),
            CallbackQueryHandler(back, pattern=str(BACK_TO_MAIN_MENU)),
        ],
        EDIT_PROFILE_RECEIVE: [
            CallbackQueryHandler(download_essay_text, pattern="^DOWNLOAD_ESSAY$"),
            CallbackQueryHandler(pagination_callback, pattern="^edit_profile#[0-9]+#(.*)$"),
            MessageHandler(
                filters.TEXT & ~filters.COMMAND | filters.Document.ALL | filters.PHOTO,
                edit_profile_receive,
            ),
        ],
    },
    fallbacks=[CommandHandler("cancel", cancel), MessageHandler(filters.Regex("^☑ Done$"), done)],
    name="settings_conv",
)
