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
from telegram.helpers import escape_markdown

from components.core.functions.database import get_tutor, update_tutor_field
from components.core.functions.decorators import registration_required, typing
from components.utils.constants import FIELD_NOT_PROVIDED
from components.utils.keyboard import build_checkbox_menu
from components.utils.util import (
    extract_essay_text,
    format_field_name,
    get_editable_fields,
    get_validator_pattern,
    truncate_str,
)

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


async def load_tutor(tutor_id: int) -> Dict[str, Any]:
    """
    Load tutor data from the database and perform data transformations
    to make it more convenient to work with.
    """
    tutor = await get_tutor(tutor_id)

    # Transform data for a more convenient format
    full_name = f"{tutor['first_name']} {tutor['last_name']}"
    phone_1, phone_2 = tutor["phone_numbers"]
    phone_2 = phone_2 or FIELD_NOT_PROVIDED
    gender = {
        "M": "Male",
        "F": "Female",
    }[tutor["gender"]]
    dormitory = tutor["dormitory"] or FIELD_NOT_PROVIDED
    tutoring_locations = ", ".join(tutor["tutoring_locations"])
    tutoring_grade_levels = ", ".join(tutor["tutoring_grade_levels"])
    tutoring_subjects = ", ".join(tutor["tutoring_subjects"])
    emergency_contact_info = (
        f"{tutor['emergency_contact_info']['first_name']} | "
        f"{tutor['emergency_contact_info']['last_name']} | "
        f"{tutor['emergency_contact_info']['relation']} | "
        f"{tutor['emergency_contact_info']['phone']}"
    )

    # Prepare a dict with potentially useful original data points
    original_data = {
        "tutor_id": tutor["tutor_id"],
        "username": tutor["username"],
        "date_of_birth": tutor["date_of_birth"],
        "email": tutor["email"],
        "location": tutor["location"],
        "acadamic_status": tutor["acadamic_status"],
        "cgpa": tutor["cgpa"],
        "field_of_study": tutor["field_of_study"],
        "college": tutor["college"],
        "self_introduction_essay": tutor["self_introduction_essay"],
        "created_at": tutor["created_at"],
        "updated_at": tutor["updated_at"],
        "job_notifications_sent": tutor["job_notifications_sent"],
        "notification_preferences": tutor["notification_preferences"],
    }

    # Create the final dict with transformed data
    transformed_data = {
        "full_name": full_name,
        "phone_1": phone_1,
        "phone_2": phone_2,
        "gender": gender,
        "dormitory": dormitory,
        "tutoring_locations": tutoring_locations,
        "tutoring_grade_levels": tutoring_grade_levels,
        "tutoring_subjects": tutoring_subjects,
        "emergency_contact_information": emergency_contact_info,
    }

    return {**transformed_data, **original_data}


@registration_required
async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user = message.from_user
    conv_data = context.user_data.setdefault("settings_conv", {})
    
    # Update conversation data with tutor information
    tutor = await load_tutor(user.id)
    conv_data["tutor"] = tutor
    
    reply_markup = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await message.reply_text("Settings", reply_markup=reply_markup)

    return SELECTING_SETTINGS


@typing
async def manage_notifications(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user = message.from_user
    conv_data = context.user_data["settings_conv"]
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
    query = update.callback_query
    user = update.effective_user
    chat = update.effective_chat
    conv_data = cast(Dict[str, Any], context.user_data["settings_conv"])
    tutor = conv_data["tutor"]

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
            await update_tutor_field(user_id, "notification_preferences", cbd_state)
            cast(Dict[str, bool], conv_data["current_cbd_state"]).clear()

            await query.delete_message()
            await context.bot.send_message(
                chat_id=chat.id,
                text="✅ Your <b>notification setting</b> has been successfully updated!",
                parse_mode=ParseMode.HTML,
                reply_markup=ReplyKeyboardRemove(),
            )
            return END
        else:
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

    # Pagination logic for displaying buttons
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


async def pagination_callback(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query

    await query.answer()
    current_page = int(query.data.split("#")[-1])

    # Get editable fields and format button text
    editable_fields = get_editable_fields()
    field_buttons = [
        InlineKeyboardButton(
            text=f"Edit {format_field_name(field)}",
            callback_data=f"EDIT_PROFILE {field}",
        )
        for field in editable_fields
    ]

    # Pagination logic for displaying buttons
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

    await query.edit_message_text(
        "Select the field you want to edit:", reply_markup=paginator.markup
    )


async def edit_profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    query = update.callback_query
    conv_data = context.user_data["settings_conv"]
    tutor = conv_data["tutor"]

    await query.answer()
    _, field = query.data.split()

    # Get current value from tutor data (truncate essay if needed)
    current_value = tutor[field]
    if field == "self_introduction_essay":
        current_value = truncate_str(current_value, 150)
    text = (
        f"<b>{format_field_name(field)}</b>:"
        f"{"\n" if field == "self_introduction_essay" else " "}{current_value}\n\n"
        f"Enter your new {format_field_name(field).lower()}:"
    )

    # Determine pagination details
    editable_fields = get_editable_fields()
    field_index = editable_fields.index(field)
    page_size = 5
    previous_page = field_index // page_size + 1
    
    reply_markup = InlineKeyboardMarkup.from_button(
        InlineKeyboardButton("« Back", callback_data=f"edit_profile#{previous_page}")
    )
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup)

    conv_data["selected_field"] = field

    return EDIT_PROFILE_RECEIVE


@typing
async def edit_profile_receive(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[int]:
    message = update.message
    user = message.from_user
    conv_data = context.user_data["settings_conv"]
    tutor = conv_data["tutor"]
    selected_field = conv_data["selected_field"]

    # Handle self-introduction essay separately
    if selected_field == "self_introduction_essay":
        new_essay_text = await extract_essay_text(update, context)
        if not new_essay_text:
            return
        new_value = new_essay_text
    
    # Handle other fields with basic validation
    elif message and message.text:
        new_value = escape_markdown(message.text, version=2)
        
    else:
        await message.reply_text("You entered an invalid value. Please try again.", do_quote=True)
        return

    # Check if the value has actually changed
    if new_value == tutor[selected_field]:
        text = (
            "No changes were detected. Please make sure you've made some changes and try again."
        )
        await message.reply_text(text, do_quote=True)
        return

    pattern = get_validator_pattern(selected_field)
    match = cast(Match[str], re.search(pattern, new_value))
    if not match:
        await message.reply_text("You entered an invalid value. Please try again.", do_quote=True)
        return

    # Handle updates for specific fields
    if selected_field == "full_name":
        await update_tutor_field(user.id, "first_name", match.group(1).capitalize())
        await update_tutor_field(user.id, "last_name", match.group(2).capitalize())

    elif selected_field == "phone_1":
        if new_value != tutor["phone_2"]:
            await update_tutor_field(user.id, "phone_numbers.0", new_value)
        else:
            text = (
                "Looks like both phone numbers are identical. "
                "Please enter a different phone number for Phone 1."
            )
            await message.reply_text(text, do_quote=True)

    elif selected_field == "phone_2":
        if new_value != tutor["phone_1"]:
            if new_value == FIELD_NOT_PROVIDED:
                new_value = None
            await update_tutor_field(user.id, "phone_numbers.1", new_value)
        else:
            text = (
                "Looks like both phone numbers are identical. "
                "Please enter a different phone number for Phone 2."
            )
            await message.reply_text(text, do_quote=True)

    elif selected_field == "gender":
        gender = {
            "Male": "M",
            "Female": "F",
        }[new_value]
        await update_tutor_field(user.id, selected_field, gender)

    elif selected_field == "dormitory":
        if new_value == FIELD_NOT_PROVIDED:
            new_value = None
        await update_tutor_field(user.id, selected_field, new_value)

    elif selected_field in ["tutoring_locations", "tutoring_grade_levels", "tutoring_subjects"]:
        await update_tutor_field(user.id, selected_field, new_value.split(", "))

    elif selected_field == "cgpa":
        await update_tutor_field(user.id, selected_field, float(new_value))

    elif selected_field == "emergency_contact_information":
        if match.group(4) == tutor["phone_1"] or match.group(4) == tutor["phone_2"]:
            text = (
                "Looks like the emergency contact phone number matches one of your phone "
                "numbers. Please provide a different phone number for your emergency contact."
            )
            await message.reply_text(text, do_quote=message.build_reply_arguments(match.group(4)))
            return

        emergency_contact_info = {
            "first_name": match.group(1).capitalize(),
            "last_name": match.group(2).capitalize(),
            "relation": match.group(3).capitalize(),
            "phone": match.group(4),
        }
        await update_tutor_field(user.id, "emergency_contact_info", emergency_contact_info)

    else:
        await update_tutor_field(user.id, selected_field, new_value)

    text = (
        f"✅ Your <b>{format_field_name(selected_field).lower()}</b> "
        "has been successfully updated!"
    )
    await message.reply_html(text, reply_markup=ReplyKeyboardRemove())

    # Clear the callback data cache to prevent unintended back button behavior
    context.bot.callback_data_cache.clear_callback_data()

    return END


async def done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handle the `Done` callback. Repliy to the message with its own text,
    remove the reply keyboard, and end the conversation.
    """
    message = update.message
    conv_data = cast(Dict[str, Any], context.user_data["settings_conv"])
    conv_data.clear()

    await message.reply_text(message.text, reply_markup=ReplyKeyboardRemove())

    return END


async def back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """
    Handle the `BACK_TO_MAIN_MENU` callback. Remove the keyboard, switch the state to
    `SELECTING_SETTINGS` (effectively returning to the main menu), and send a message
    with the Settings option and a keyboard.
    """
    query = update.callback_query
    chat = update.effective_chat

    await query.answer()
    await query.delete_message()

    reply_markup = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await context.bot.send_message(chat.id, text="Settings", reply_markup=reply_markup)

    return SELECTING_SETTINGS


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel the conversation."""
    message = update.message
    conv_data = cast(Dict[str, Any], context.user_data["settings_conv"])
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
            CallbackQueryHandler(edit_profile_callback, pattern="^EDIT_PROFILE"),
            CallbackQueryHandler(pagination_callback, pattern="^edit_profile#[0-9]+$"),
            MessageHandler(
                filters.TEXT & ~filters.COMMAND | filters.Document.ALL | filters.PHOTO,
                edit_profile_receive,
            ),
        ],
    },
    fallbacks=[CommandHandler("cancel", cancel)],
    name="settings_conv",
)
