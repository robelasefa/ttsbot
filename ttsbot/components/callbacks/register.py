import datetime
import html
import re
from typing import Any, Dict, Match, cast

from telegram import (
    Update,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    LinkPreviewOptions,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from telegram.constants import ParseMode, ChatAction
from telegram.error import BadRequest
from telegram.ext import (
    ContextTypes,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
)

from components.core.functions.database import (
    check_unique_fields,
    get_tutor,
    register_tutor,
    update_tutor_field,
)
from components.utils.constants import SUPPORT_GROUP_USERNAME, FIELD_NOT_PROVIDED
from components.core.functions.decorators import typing, wait
from components.utils.keyboard import build_checkbox_menu
from components.utils.util import (
    truncate_str,
    get_validator_pattern,
    format_field_name,
)


END = ConversationHandler.END
(
    START_CONVERSATION,
    RESTART_CONVERSATION,
    DESCRIBING_SELF,
    END_DESCRIBING,
    VALIDATE_CREDENTIALS,
    SETUP_NOTIFICATIONS,
) = map(chr, range(6))
(
    ASK_NAME,
    ASK_GENDER,
    ASK_DATE_OF_BIRTH,
    ASK_PHONE_1,
    ASK_PHONE_2,
    ASK_EMAIL,
    ASK_LOCATION,
    ASK_DORMITORY,
    ASK_TUTORING_LOCATIONS,
    ASK_ACADAMIC_STATUS,
    ASK_CGPA,
    ASK_FIELD_OF_STUDY,
    ASK_COLLEGE,
    ASK_TUTORING_GRADE_LEVELS,
    ASK_TUTORING_SUBJECTS,
    ASK_EMERGENCY_CONTACT_INFO,
    ASK_SELF_INTRODUCTION_ESSAY,
) = map(chr, range(6, 23))

def format_credentials(conv_data: Dict[str, Any]) -> str:
    """Helper function for formatting the gathered tutor info."""
    escaped_dict = {}
    conv_data["essay"] = truncate_str(conv_data["self_introduction_essay"][0], 100)

    for key, value in conv_data.items():
        if isinstance(value, str):
            escaped_dict[key] = html.escape(value)
        else:
            escaped_dict[key] = value
    conv_data = escaped_dict

    facts = []
    for key, value in conv_data.items():
        if isinstance(value, (str, int, float)) and not isinstance(value, bool):
            facts.append(f"<b>{format_field_name(key)}</b>: {value}")

    return "\n\n".join(facts)

@typing
async def register(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Register a tutor through an interactive conversation, collecting necessary information."""
    message = update.message
    user = update.effective_user
    chat = update.effective_chat
    context.user_data.setdefault("registeration_conv", {})
    
    if (await get_tutor(user.id)):
        text = (
            "You have already registered. If you wish to edit your "
            "profile, please use the /settings command."
        )
        await message.reply_text(text)
        return END

    text = (
        f"👋 Hi <b>{user.first_name}</b>! Let's get to you know better!\n\n"
        "Please provide some details to personalize your experience with us. "
        "We kindly ask that you fill out all required information as there "
        "are no optional fileds. Each piece of information is crucial for "
        "us to assist you effectively.\n\n"
        "As a friendly reminder, please ensure the accuracy of the information provided "
        "as giving incorrect details is <strong>NOT</strong> permitted to maintain data integrity. "
        "While changes may be allowed after the conversation ends, it's essential "
        "to provide accurate details for an optimal experience. We encourage you to "
        "double-check your information before finalizing.\n\n"
        "Please note that for some fields, we have included examples to guide you on the "
        "expected format. Kindly provide your information <strong>exactly as shown in the "
        "examples</strong> to ensure accuracy.\n\n"
        "After entering your information, you'll have the opportunity to review and revise "
        "any details before finalizing. Your data accuracy is important to us!\n\n"
        "When you're ready to get started, simply click the <b>Start</b> button below. Alternatively, "
        "if you wish to cancel the conversation, feel free to use the command <b>/cancel</b>\n\n"
        "Please don't hesitate to ask for clarification or assistance at any point during the process. "
        f'<b><a href="https://t.me/{SUPPORT_GROUP_USERNAME}">We are here</a></b> to guide you every step of the way.'   
    )
    reply_markup = InlineKeyboardMarkup.from_button(
        InlineKeyboardButton("🚀 Start", callback_data=str(START_CONVERSATION))
    )
    await context.bot.send_message(
        chat_id=chat.id,
        text=text,
        parse_mode=ParseMode.HTML,
        reply_markup=reply_markup,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )

    return DESCRIBING_SELF

async def describing_self(update: Update, _: ContextTypes.DEFAULT_TYPE) -> str:
    query = update.callback_query

    await query.answer()
    await query.edit_message_text("To get started, please provide your full name.")

    return ASK_NAME

async def ask_for_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("full_name")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if " " not in user_input:
            text = (
                "Invalid format. Make sure to provide both your "
                "first name and last name separated by space."
            )
        elif not user_input.replace(" ", "").isalpha():
            text = (
                "Your name should only contain alphabetic characters. "
                "Please check for any special characters or numbers. "
            )
        elif len(user_input.split()) != 2:
            text = (
                "Please provide exactly two names: your first "
                "name and last name separated by a space."
            )
        else:
            text = (
                "There was an issue with the format of your name. "
                "Please provide your first name and last name."
            )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["first_name"] = match.group(1).capitalize()
    conv_data["last_name"] = match.group(2).capitalize()

    reply_keyboard = [["Male", "Female"]]
    reply_markup = ReplyKeyboardMarkup(
        keyboard=reply_keyboard,
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Male or Female",
    )
    await message.reply_text(
        "Please select your gender:", reply_markup=reply_markup
    )

    return ASK_GENDER


async def ask_for_phone_1(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("phone_1")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if not user_input.startswith("+251"):
            text = (
                "Invalid phone number format. Make sure "
                "it starts with the country code (+251)."
            )
        else:
            text = (
                "There was an issue with the format of your phone "
                "number. Please provide a valid phone number."
            )
        await message.reply_text(text, do_quote=True)
        return
    
    conv_data["phone_1"] = match.string

    text = (
        "If you have a second phone number for contact purposes, "
        "please enter it below. Otherwise, use /skip to proceed."
    )
    await message.reply_text(text)

    return ASK_PHONE_2

async def ask_for_phone_2(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("phone_2")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if not user_input.startswith("+251"):
            text = (
                "Invalid phone number format. Make sure "
                "it starts with the country code (+251)."
            )
        else:
            text = (
                "There was an issue with the format of your phone "
                "number. Please provide a valid phone number."
            )
        await message.reply_text(text, do_quote=True)
        return
    
    if user_input == conv_data["phone_1"]:
        text = (
            "Phone 2 cannot be the same as Phone 1. "
            "Please provide distinct phone numbers."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["phone_2"] = match.string

    await message.reply_text("Please enter your email:")

    return ASK_EMAIL

async def skip_phone_2(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    conv_data = context.user_data["registeration_conv"]
    
    conv_data["phone_2"] = FIELD_NOT_PROVIDED
    await message.reply_text("Please enter your email:")
    
    return ASK_EMAIL

async def ask_for_email(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("email")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "Invalid email address format. Please enter a valid email address."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["email"] = match.string

    await message.reply_text("Please enter your current location:")
    
    return ASK_LOCATION

async def ask_for_gender(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    gender = {
        "Male": "M",
        "Female": "F",
    }[user_input]
    conv_data["gender"] = gender
    
    await message.reply_text(
        "Please enter your age in YYYY-MM-DD format:",
        reply_markup=ReplyKeyboardRemove(),
    )

    return ASK_DATE_OF_BIRTH

async def ask_for_date_of_birth(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    pattern = get_validator_pattern("date_of_birth")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if not user_input.isdigit():
            text = (
                "Invalid input. Please provide your date of birth in YYYY-MM-DD format."
            )
        else:
            text = (
                "There was an issue with the format of your age. "
                "Please enter your date of birth in YYYY-MM-DD format."
            )
        await message.reply_text(text, do_quote=True)
        return
    
    current_date = datetime.date.today()
    year, month, day = map(int, user_input.split('-'))
    
    try:
        tutor_dob = datetime.date(year, month, day)
    except ValueError:
        text = (
            "There was an issue with the format of your age. "
            "Please enter your date of birth in YYYY-MM-DD format."
        )
        await message.reply_text(text, do_quote=True)
        return
    
    tutor_age = (
        current_date.year
        - tutor_dob.year
        - ((current_date.month, current_date.day) < (tutor_dob.month, tutor_dob.day))
    )
   
    if int(tutor_age) < 18:
        text = (
            "You must be at least 18 years old to "
            "proceed. Please provide a valid age."
        )
        await message.reply_text(text, do_quote=True)
        return
    elif int(tutor_age) > 120:
        text = (
            "Please provide a valid age below 120 years."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["date_of_birth"] = match.string
    
    await message.reply_html(
        "Please enter your phone number with the country code included."
    )

    return ASK_PHONE_1

async def ask_for_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    conv_data["location"] = user_input

    text = (
        "If you reside in a dormitory, please provide your "
        "dormitory details below. Otherwise, use /skip to proceed."
    )
    await message.reply_text(text)

    return ASK_DORMITORY

async def ask_for_dormitory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    if len(user_input) > 50:
        text = (
            "Dormitory name is too long. Please provide a "
            "dormitory name with fewer than 50 characters."
        )
        await message.reply_text(text, do_quote=True)
        return
    
    conv_data["dormitory"] = user_input

    text = (
        "Please enter the names of places near you where you "
        "can easily provide tutoring. These locations should "
        "be within a distance that's not more than one taxi "
        "ride away in terms of both distance and cost from "
        "Mexico-Bole in Addis Ababa. Proivde the names by "
        "their common name for easier identification.\n"
        "e.g, <b>Tulu Dimtu, Kilinto, Kaliti</b>"
    )
    await message.reply_html(text)

    return ASK_TUTORING_LOCATIONS

async def skip_dormitory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    conv_data = context.user_data["registeration_conv"]
    
    conv_data["dormitory"] = FIELD_NOT_PROVIDED
    text = (
        "Please enter the names of places near you where you "
        "can easily provide tutoring. These locations should "
        "be within a distance that's not more than one taxi "
        "ride away in terms of both distance and cost from "
        "Mexico-Bole in Addis Ababa. Proivde the names by "
        "their common name for easier identification.\n"
        "e.g, <b>Tulu Dimtu, Kilinto, Kaliti</b>"
    )
    await message.reply_html(text)
    
    return ASK_TUTORING_LOCATIONS

async def ask_for_tutoring_locations(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("tutoring_locations")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "Invalid tutoring locations format. Please separate each location by a comma."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["tutoring_locations"] = match.string

    text = (
        "Select one of the following options that best "
        "describes your current acadamic status. This "
        "information helps us understand your background "
        "and expertise in tutoring."
    )
    reply_keyboard = [
        ["College Student", "Teacher"],
        ["Graduate", "Postgraduate"],
    ]
    reply_markup = ReplyKeyboardMarkup(
        reply_keyboard, resize_keyboard=True, one_time_keyboard=True
    )
    await message.reply_text(text, reply_markup=reply_markup)

    return ASK_ACADAMIC_STATUS

async def ask_for_acadamic_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    conv_data["acadamic_status"] = user_input

    text = (
        "Please share your Cumulative Grade Point Average (CGPA) so "
        "far. This helps us understand your academic achivements "
        "and qualifications for tutoring opportunities.\n"
        "e.g, <b>3.6</b>"
    )
    await message.reply_html(text, reply_markup=ReplyKeyboardRemove())

    return ASK_CGPA

async def ask_for_cgpa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("cgpa")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "Invalid CGPA format. Please enter a valid CGPA between 1 and 4."
        )
        await message.reply_text(text, do_quote=True)
        return
    
    conv_data["cgpa"] = float(match.string)

    text = (
        "Please specify your field of study or major. "
        "This helps us match you with tutoring opportunities "
        "that align with your acadamic background and expertise.\n"
        "e.g, <b>Software Engineering</b>"
    )
    await message.reply_html(text)

    return ASK_FIELD_OF_STUDY

async def ask_for_field_of_study(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    if len(user_input) > 50:
        text = (
            "Field of study is too long. Please provide a "
            "field of study with fewer than 50 characters."
        )
        await message.reply_text(text, do_quote=True)
        return
    
    text = (
        "Please enter the name of the college you "
        "are currently attending or have attended.\n"
        "e.g, <b>Ambo University</b>"
    )
    await message.reply_html(text)

    conv_data["field_of_study"] = user_input

    return ASK_COLLEGE

async def ask_for_college(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    if len(user_input) > 50:
        text = (
            "College name is too long. Please provide a "
            "field of study with fewer than 50 characters."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["college"] = user_input

    text = (
        "Please indicate the grade levels you're interested in tutoring.\n"
        "e.g, <b>11-12</b> or <b>KG-4</b> or <b>5-6, 9-10</b>"
    )
    await message.reply_html(text)

    return ASK_TUTORING_GRADE_LEVELS

async def ask_for_tutoring_grade_levels(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    pattern = get_validator_pattern("tutoring_grade_levels")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "Invalid tutoring grade levels format. Please "
            "enter each grade level in the correct format."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["tutoring_grade_levels"] = match.string

    text = (
        "Please list the subjects you excel in or are proficient at tutoring.\n"
        "e.g, <b>Natural Science</b> or <b>History</b> or <b>Maths, Physics</b>"
    )
    await message.reply_html(text)

    return ASK_TUTORING_SUBJECTS

async def ask_for_tutoring_subjects(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("tutoring_subjects")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "Invalid tutoring subjects format. Please separate each subject by a comma."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["tutoring_subjects"] = user_input

    text = (
        "Please provide the contact information a person who "
        "can be reached on your behalf in case of emergency. "
        "Enter the details in the following format:\n"
        "<code>Name of the person | Relation | Phone number</code>\n"
        "e.g, <b>Girum Haile | Uncle | +251994000000</b>"
    )
    await message.reply_html(text)

    return ASK_EMERGENCY_CONTACT_INFO

async def ask_for_emergency_contact_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = get_validator_pattern("emergency_contact_info")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "Invalid format for emergency contact information. Please follow "
            "the format: <code>Name of the person | Relation | Phone number</code>"
        )
        await message.reply_html(text, do_quote=True)
        return

    if (
        match.group(4) == conv_data["phone_1"]
        or match.group(4) == conv_data["phone_2"]
    ):
        text = (
            "The emergency contact phone number cannot be the same as your "
            "Phone 1 or Phone 2. Please provide distinct phone numbers."
        )
        await message.reply_text(
            text, do_quote=message.build_reply_arguments(match.group(4))
        )
        return

    conv_data["emergency_contact_info"] = {
        "first_name": match.group(1).capitalize(),
        "last_name": match.group(2).capitalize(),
        "relation": match.group(3).capitalize(),
        "phone": match.group(4),
    }
    conv_data["emergency_contact_information"] = user_input

    text = (
        "As a final step, let's dive a bit deeper into who you are. Please "
        "take a moment to write an essay (between 500 to 800 words) introducing "
        "yourself, your background, your passion for tutoring, and any other detail "
        "you would like to share.\n\n"
        "It would be great if you could include the following aspects in your essay:\n\n"
        "1. <b>High School Education</b>: Please mention the name of the high school to "
        "provide background on your educational journey.\n\n"
        "2. <b>Skills</b>: Highlight any skills you possess, with a focus on your English "
        "speaking proficiency.\n\n"
        "3. <b>Teaching Philosophy</b>: Share your teaching philosophy or approach. This "
        "could include your beliefs about education, methods you use to encourage students, "
        "and your overall approach to tutoring."
    )
    await message.reply_html(text)

    return ASK_SELF_INTRODUCTION_ESSAY

async def ask_for_self_introduction_essay(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    chat = update.effective_chat
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    word_count = len(user_input.split())
    if word_count < 500:
        text = (
            "Your self-introduction essay is too short. "
            "Please provide more details."
        )
        await message.reply_text(text, do_quote=True)
        return
    elif word_count > 800:
        text = (
            "Your self-introduction essay is too long. "
            "Please limit your essay to 800 words."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["self_introduction_essay"] = [user_input]

    await chat.send_action(ChatAction.TYPING)
    text = (
        f"This is the information you have shared with us:"
        f"\n\n<b>{"_" * 35}</b>\n\n{format_credentials(conv_data)}\n\n<b>{"_" * 35}</b>\n\n"
        f"🔍 Please review the information provided. If everthing is correct, press "
        "<b>Contniue</b> to proceed. If you need to make changes or start over, "
        "press <b>Restart</b> to return to the beginning of the conversation."
    )
    reply_markup = InlineKeyboardMarkup.from_column(
        [
            InlineKeyboardButton("Restart", callback_data=str(RESTART_CONVERSATION)),
            InlineKeyboardButton("Continue", callback_data=str(VALIDATE_CREDENTIALS)),
        ]
    )
    await message.reply_html(text, reply_markup=reply_markup)

    return END_DESCRIBING

async def restart_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Restart a conversation."""
    query = update.callback_query
    conv_data = cast(Dict[str, Any], context.user_data["registeration_conv"])
    conv_data.clear()

    text = (
        "Don't worry at all! We're here to help "
        "you get everything right. <strong>Make sure you "
        "provide your information accurately this time.</strong>"
    )
    reply_markup = InlineKeyboardMarkup.from_button(
        InlineKeyboardButton("🚀 Start", callback_data=str(START_CONVERSATION))
    )
    await query.answer()
    await query.edit_message_text(
        text, parse_mode=ParseMode.HTML, reply_markup=reply_markup
    )
    
    return DESCRIBING_SELF

@wait("Validating Credentials...", sleep=2)
@typing
async def validate_credentials(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Validate tutor credentials and update tutor data."""
    query = update.callback_query
    user = update.effective_user
    chat = update.effective_chat
    conv_data = context.user_data["registeration_conv"]
    
    await query.answer()
    await query.edit_message_reply_markup(None)
    
    async def finalize_credentials(conv_data: Dict[str, Any]) -> None:
        """
        Finalize tutor registration by storing data, setting notification preferences,
        and prompting the user to select notification methods.
        """
        await register_tutor(conv_data)

        text = (
            "Almost done!\n\nNow, let's set up how you'd like "
            "to receive job post notifications. Please select "
            "your preferred notification method:"
        )
        conv_data["notification_preferences"] = {"telegram": True, "sms": False}
        cbd_state = cast(Dict[str, bool], conv_data["notification_preferences"])
        cbd_text = {cbd: format_field_name(cbd) for cbd in cbd_state}
        
        footer_button = InlineKeyboardButton(
            "Done", callback_data=f"SETUP_NOTIFICATIONS done_{user.id}"
        )
        reply_markup = build_checkbox_menu(
            cbd_state=cbd_state,
            cbd_text=cbd_text,
            cbd_prefix="SETUP_NOTIFICATIONS",
            footer_buttons=footer_button,
        )
        await context.bot.send_message(
            chat.id, text=text, reply_markup=reply_markup
        )

    # Prepare final tutor data
    conv_data["tutor_id"] = user.id
    conv_data["username"] = user.username
    conv_data["dormitory"] = None if conv_data["dormitory"] == FIELD_NOT_PROVIDED else conv_data["dormitory"]
    conv_data["phone_2"] = None if conv_data["phone_2"] == FIELD_NOT_PROVIDED else conv_data["phone_2"]
    conv_data["phone"] = [conv_data["phone_1"], conv_data["phone_2"]]
    conv_data["tutoring_locations"] = cast(str, conv_data["tutoring_locations"]).split(", ")
    conv_data["tutoring_grade_levels"] = cast(str, conv_data["tutoring_grade_levels"]).split(", ")
    conv_data["tutoring_subjects"] = cast(str, conv_data["tutoring_subjects"]).split(", ")
    conv_data["self_introduction_essay"] = conv_data["self_introduction_essay"][0]
    
    # Check for unique fields
    is_unique = await check_unique_fields(conv_data)
    if not is_unique:
        text = (
            "It seems like we already have similar contact information "
            "on file.\n\n"
            "Your provided phone number(s) or email address might already be "
            "associated with another tutor in our database.\n\n"
            "Please verify the accuracy of your details and consider checking "
            "for any typos. If you believe there may have been a mistake or "
            "need further assistance, feel free to reach out to our "
            f'<b><a href="https://t.me/{SUPPORT_GROUP_USERNAME}">Support Team</a></b>\n\n'
            "Thank you for your understanding!"
        )
        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
        return END
    
    # Finalize registration process
    await finalize_credentials(conv_data)
    
    return SETUP_NOTIFICATIONS

async def setup_notifications(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    """
    Set up notifications for a tutor after finishing registration.

    This function uses the same logic as in `settings.py` for managing notification preferences,
    but here it's specifically used to set them up during registration completion.
    """
    query = update.callback_query
    user = update.effective_user
    chat = update.effective_chat
    conv_data = cast(Dict[str, Any], context.user_data["registeration_conv"])

    await query.answer()
    _, cbd = query.data.split()

    if conv_data.get("current_cbd_state"):
        notification_preferences = conv_data["current_cbd_state"]
        is_selection_made = True  # User made a selection in this interaction
    else:
        notification_preferences = conv_data["notification_preferences"]
        is_selection_made = False  # No selection made yet

    cbd_state = cast(Dict[str, bool], notification_preferences)
    cbd_text = {cbd: format_field_name(cbd) for cbd in cbd_state}

    footer_button = InlineKeyboardButton(
        "Done", callback_data=f"SETUP_NOTIFICATIONS done_{user.id}",
    )
    get_markup = lambda current_cbd_state: (
        build_checkbox_menu(
            cbd_state=current_cbd_state,
            cbd_text=cbd_text,
            cbd_prefix="SETUP_NOTIFICATIONS",
            footer_buttons=footer_button,
        )
    )

    if cbd.startswith("done"):
        user_id = int(cbd.split("_")[-1])

        await update_tutor_field(user_id, "notification_preferences", cbd_state)
        if is_selection_made:
            cast(Dict[str, bool], conv_data["current_cbd_state"]).clear()

        await query.edit_message_text(
            text="✅ Your <b>notification setting</b> has been successfully updated!",
            parse_mode=ParseMode.HTML,
        )
        
        @wait(
            "⌛️ <b>Finalizing your registration...  We'll notify you once it's complete.</b>",
            sleep=6,
        )
        @typing
        async def send_registration_congrats(_: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
            """Send a congratulations message to the tutor upon finishing registration."""
            text = (
                f"🎉 <b>Congratulations, {user.first_name}!\n\n"
                "You have successfully completed your tutor registration process.</b>"
            )
            await context.bot.send_message(
                chat.id, text=text, parse_mode=ParseMode.HTML
            )
        
        # Send congratulations message
        await send_registration_congrats(update, context)
        
        return END
    else:
        cbd_state[cbd] = not cbd_state[cbd]
        conv_data["current_cbd_state"] = cbd_state

        try:
            await query.edit_message_reply_markup(reply_markup=get_markup(cbd_state))
        except BadRequest as exc:
            # Ignore users clicking the button too quickly
            if "Message is not modified" not in exc.message:
                raise exc
    
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancel a conversation and clear conversation data."""
    message = update.message
    conv_data = cast(Dict[str, Any], context.user_data["registeration_conv"])    
    conv_data.clear()

    await message.reply_text("Registration cancelled.")
    
    return END


registeration_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("register", register)],
        states={
            DESCRIBING_SELF: [
                CallbackQueryHandler(describing_self, pattern="^" + str(START_CONVERSATION) + "$")
            ],
            ASK_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_name)
            ],
            ASK_PHONE_1: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_phone_1)
            ],
            ASK_PHONE_2: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_phone_2),
                CommandHandler("skip", skip_phone_2),
            ],
            ASK_EMAIL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_email)
            ],
            ASK_GENDER: [
                MessageHandler(filters.Regex(get_validator_pattern("gender")), ask_for_gender)
            ],
            ASK_DATE_OF_BIRTH: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_date_of_birth)
            ],
            ASK_LOCATION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_location)
            ],
            ASK_DORMITORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_dormitory),
                CommandHandler("skip", skip_dormitory),
            ],
            ASK_TUTORING_LOCATIONS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_tutoring_locations)
            ],
            ASK_ACADAMIC_STATUS: [
                MessageHandler(filters.Regex(get_validator_pattern("acadamic_status")), ask_for_acadamic_status)
            ],
            ASK_CGPA: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_cgpa)
            ],
            ASK_FIELD_OF_STUDY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_field_of_study)
            ],
            ASK_COLLEGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_college)
            ],
            ASK_TUTORING_GRADE_LEVELS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_tutoring_grade_levels)
            ],
            ASK_TUTORING_SUBJECTS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_tutoring_subjects)
            ],
            ASK_EMERGENCY_CONTACT_INFO: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_emergency_contact_info)
            ],
            ASK_SELF_INTRODUCTION_ESSAY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_self_introduction_essay)  
            ],
            END_DESCRIBING: [
                CallbackQueryHandler(restart_conversation, pattern="^" + str(RESTART_CONVERSATION) + "$"),
                CallbackQueryHandler(validate_credentials, pattern="^" + str(VALIDATE_CREDENTIALS) + "$"),
            ],
            SETUP_NOTIFICATIONS: [
                CallbackQueryHandler(setup_notifications, pattern="^SETUP_NOTIFICATIONS")
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        name="registeration_conv",
)
