import re
from typing import Any, Dict, List, Optional, Union, Match, cast

from telegram import (
    Update,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from telegram.ext import (
    ContextTypes,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
)
from telegram.constants import ParseMode, ChatAction

from components.core.functions.decorators import registration_required, wait
from components.core.functions.dbfunctions import get_tutor, update_tutor_field
from components.utils.constants import FIELD_VALIDATORS
from components.utils.keyboard import arrange_menu, build_checkbox_menu
from components.utils.util import can_edit_profile, get_dtm_str


END = ConversationHandler.END
(   
    SELECTING_SETTINGS,
    EDITING_IN_PROGRESS,
    PROFILE_EDITED,
    BACK_TO_MAIN_MENU,
) = map(chr, range(4))
(
    MANAGE_NOTIFICATIONS,
    EDIT_PROFILE,
    EDIT_PROFILE_RECEIVE,
)= map(chr, range(4, 7))

main_menu = [
    ["Manage Notifications", "Edit Profile"],
    ["Done"],
]

def load_tutor(
    tutor: Dict[str, Union[str, int, float, List, Dict]]
) -> Dict[str, Union[str, int, float, List, Dict]]:
    """Load tutor data from the database and perform data transformations to make it more convenient to work with."""
    tutor["name"] = tutor.pop("first_name") + " " + tutor.pop("last_name")
    tutor["phone_1"], tutor["phone_2"] = tutor.pop("phone")
    tutor["tutoring_locations"] = ", ".join(tutor.pop("tutoring_locations"))
    tutor["tutoring_grade_levels"] = ", ".join(tutor.pop("tutoring_grade_levels"))
    tutor["tutoring_subjects"] = ", ".join(tutor.pop("tutoring_subjects"))
    emergency_contact_info = tutor.pop("emergency_contact_info")
    tutor["emergency_contact_information"] = (
        emergency_contact_info["first_name"]
        + " | " + emergency_contact_info["last_name"]
        + " | " + emergency_contact_info["relation"]
        + " | " + emergency_contact_info["phone"]
    )
    return tutor

@registration_required
async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    context.user_data.setdefault("settings_conv", {})

    await message.reply_text(
        "Settings",
        reply_markup=ReplyKeyboardMarkup(
            main_menu, resize_keyboard=True
        ),
    )

    return SELECTING_SETTINGS

async def manage_notifications(update: Update, _: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user = message.from_user

    tutor = load_tutor(await get_tutor(user.id))
    cbd_state = cast(Dict[str, bool], tutor["notification_preferences"])
    cbd_text = {data: data.upper() if data == "sms" else data.title() for data in cbd_state}

    footer_buttons=[
        InlineKeyboardButton("Done", callback_data=f"MANAGE_NOTIFICATIONS done_{user.id}"),
        InlineKeyboardButton("🔙 Back", callback_data=str(BACK_TO_MAIN_MENU)),
    ]
    reply_markup = build_checkbox_menu(
        cbd_state, cbd_text, "MANAGE_NOTIFICATIONS", footer_buttons=footer_buttons
    )

    await message.reply_text(
        "Choose the option that suits you best so you can stay "
        "updated on new job opportunities:",
        reply_markup=reply_markup,
    )

    return MANAGE_NOTIFICATIONS

async def manage_notifications_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = query.from_user

    await query.answer()
    _, data = query.data.split()

    tutor = load_tutor(await get_tutor(user.id))
    cbd_state = cast(Dict[str, bool], tutor["notification_preferences"])
    cbd_text = {data: data.upper() if data == "sms" else data.title() for data in cbd_state}

    footer_buttons=[
        InlineKeyboardButton("Done", callback_data=f"MANAGE_NOTIFICATIONS done_{user.id}"),
        InlineKeyboardButton("🔙 Back", callback_data=str(BACK_TO_MAIN_MENU)),
    ]
    get_markup = lambda cbd_state: (
        build_checkbox_menu(cbd_state, cbd_text, "MANAGE_NOTIFICATIONS", footer_buttons=footer_buttons)
    )

    if data.startswith("done"):
        user_id = int(data.split("_")[-1])
        await update_tutor_field(user_id, "notification_preferences", cbd_state)

        await query.answer("👍 Your notification setting has been successfully updated!")
        await back(update, context)
        
    else:
        cbd_state[data] = not cbd_state[data]
        await update.callback_query.edit_message_reply_markup(get_markup(cbd_state))

@wait(randomize=True)
async def edit_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    message = update.message
    user = message.from_user
    # conv_data = cast(Dict[str, Any], context.user_data["settings_conv"])

    # if not conv_data.get(EDITING_IN_PROGRESS):
    #     result = can_edit_profile(conv_data)
    #     if result is not True:
    #         days_remaining = result
    #         message.reply_text(
    #             "Hey there! It looks like you recently edited your profile. "
    #             f"You're all set to make updates again in {days_remaining} days."
    #         )
    #         return
    
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
    
    tutor = load_tutor(await get_tutor(user.id))
    field_buttons = [
        InlineKeyboardButton(
            text="Edit " + (field.upper() if field == "cgpa" else field.title().replace("_", " ")),
            callback_data=f"EDIT_PROFILE {field}",
        ) for field in tutor
        if field not in ["tutor_id", "tg_username", "notification_preferences"]
    ]
    footer_button = (
        InlineKeyboardButton("🔙 Back", callback_data=str(BACK_TO_MAIN_MENU))
    )
    
    menu = arrange_menu(buttons=field_buttons, n_cols=2, footer_buttons=footer_button) 
    message.reply_text(
        "Select the field you want to edit:",
        reply_markup=InlineKeyboardMarkup(menu),
    )
    return EDIT_PROFILE

async def edit_profile_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    query = update.callback_query
    user = query.from_user
    conv_data = context.user_data["settings_conv"]

    await query.answer()
    _, field = query.data.split()

    tutor = load_tutor(await get_tutor(user.id))
    current_value = tutor[field]
    
    await query.edit_message_text(
        f"<b>{field.title().replace("_", " ")}</b>: {current_value}\n\n"
        f"Enter your new {field.replace("_", " ")}:",
        parse_mode=ParseMode.HTML,
        reply_markup=ReplyKeyboardMarkup(
            [["🚫 Cancel"]],
            resize_keyboard=True,
            one_time_keyboard=True,
        ),
    )
    conv_data["selected_field"] = field

    return EDIT_PROFILE_RECEIVE

async def edit_profile_receive(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    user = message.from_user
    new_value = message.text
    conv_data = context.user_data["settings_conv"]

    if new_value == "Cancel":
        conv_data[EDITING_IN_PROGRESS] = True
        await edit_profile(update, context)

    tutor = load_tutor(await get_tutor(user.id))
    selected_field = conv_data["selected_field"]
    if new_value == tutor[selected_field]:
        return
    
    matched_result = cast(Match[str], re.search(FIELD_VALIDATORS[selected_field], new_value))
    if not matched_result:
        return
    
    async def field_updated(field: str):
        """Send a message confirming field update."""
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=(
                f"👍 Your "
                f"{field.upper() if field == 'cgpa' else cast(str, field).title().replace('_', ' ')} "
                "has been successfully updated!"
            ),
        )

    if selected_field == "name":
        await update_tutor_field(user.id, "first_name", matched_result.group(1).capitalize())
        await update_tutor_field(user.id, "last_name", matched_result.group(2).capitalize())
    elif selected_field == "gender":
        gender = {
            "Male": "M",
            "Female": "F",
        }[new_value]
        await update_tutor_field(user.id, selected_field, gender)
    elif selected_field == "dob":
        await update_tutor_field(user.id, selected_field, new_value)
    elif selected_field == "phone_1":
        if new_value != tutor["phone_2"]:
            await update_tutor_field(user.id, "phone.0", new_value)
    elif selected_field == "phone_2":
        if new_value != tutor["phone_1"]:
            await update_tutor_field(user.id, "phone.1", new_value)
    elif selected_field in ["tutoring_locations", "tutoring_grade_levels", "tutoring_subjects"]:
        await update_tutor_field(user.id, selected_field, new_value.split(", "))
    elif selected_field == "cgpa":
        await update_tutor_field(user.id, selected_field, float(new_value))
    elif selected_field == "emergency_contact_information":
        emergency_contact_info = {
            "first_name": matched_result.group(1).capitalize(),
            "last_name": matched_result.group(2).capitalize(),
            "relation": matched_result.group(3).capitalize(),
            "phone": matched_result.group(4),
        }
        await update_tutor_field(user.id, "emergency_contact_info", emergency_contact_info)
    else:
        await update_tutor_field(user.id, selected_field, new_value)
        
    await field_updated(selected_field)
    conv_data[PROFILE_EDITED] = True

async def done(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """
    Handle the `Done` callback_data, replying to a message with the given text and 
    removing the reply keyboard. It also updates the conversation data if the 
    profile has been edited, and returns the `END` constant.
    """
    message = update.message
    conv_data = cast(Dict[str, Any], context.user_data["settings_conv"])

    await message.reply_text(
        message.text,
        reply_markup=ReplyKeyboardRemove(),
    )
    if conv_data.get(PROFILE_EDITED):
        conv_data.get[EDITING_IN_PROGRESS] = False
        conv_data["profile_last_edit_timestamp"] = get_dtm_str()

    return END

async def back(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """
    Handle the `BACK_TO_MAIN_MENU` callback_data, removing the reply keyboard and returning 
    to the `SELECTING_SETTINGS` state to get back to the main menu.
    """
    query = update.callback_query

    await query.answer()
    await query.delete_message()

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Settings",
        reply_markup=ReplyKeyboardMarkup(
            main_menu, resize_keyboard=True
        )
    )

    return SELECTING_SETTINGS

async def cancel(update: Update, _: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel the conversation."""
    message = update.message
    
    await message.reply_text(
        "Cancelled",
        reply_markup=ReplyKeyboardRemove(),
    )

    return END


settings_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("settings", settings)],
        states={
            SELECTING_SETTINGS: [
                MessageHandler(filters.Regex("^Manage Notifications$"), manage_notifications),
                MessageHandler(filters.Regex("^Edit Profile$"), edit_profile),
                MessageHandler(filters.Regex("^Done$"), done),
            ],
            MANAGE_NOTIFICATIONS: [
                CallbackQueryHandler(manage_notifications_callback, pattern="^MANAGE_NOTIFICATIONS"),
                CallbackQueryHandler(back, pattern=str(BACK_TO_MAIN_MENU)),
            ],
            EDIT_PROFILE: [
                CallbackQueryHandler(edit_profile_callback, pattern="^EDIT_PROFILE"),
                CallbackQueryHandler(back, pattern=str(BACK_TO_MAIN_MENU)),
            ],
            EDIT_PROFILE_RECEIVE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile_receive),
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_profile),
            ]

        },
        fallbacks=[CommandHandler("cancel", cancel)],
        name="settings_conv",
)