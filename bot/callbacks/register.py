import datetime
import re
from typing import Any, Dict, Match, Optional, Union, cast

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LinkPreviewOptions,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest, TelegramError
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)
from utils.constants import FIELD_NOT_PROVIDED, SUPPORT_GROUP_USERNAME
from utils.database import check_unique_fields, get_tutor, register_tutor, update_tutor_field
from utils.decorators import typing, wait
from utils.files import extract_essay_text
from utils.menu import build_checkbox_menu
from utils.processing import format_tutor_data
from utils.shortcuts import username_link
from utils.validations import format_field_name, get_validator_pattern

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
    ASK_ESSAY,
) = map(chr, range(6, 23))


@typing
async def register(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Union[int, str]:
    """Initiates the tutor registration process through an interactive conversation."""
    message = update.message
    user = update.effective_user
    chat = update.effective_chat
    context.user_data.setdefault("registration_data", {})

    if await get_tutor(user.id):
        text = (
            "You have already registered. If you wish to edit your "
            "profile, please use the /settings command."
        )
        await message.reply_text(text)
        return END

    text = (
        f"👋 Hi there, <b>{user.first_name}</b>!\n\n"
        "To get started, answer some quick questions to personalize your experience. We'll ask "
        "for some info to personalize your journey.\n\nHere's what to keep in mind:\n\n"
        "Provide accurate details for a smooth experience. Double-check before finalizing! "
        "We'll provide examples along the way for easy reference. Ready to begin? Click "
        "<b>Start</b> or type /cancel to exit.\n\n Got questions? Our support team is "
        f"{username_link(SUPPORT_GROUP_USERNAME, "here")} to help"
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
    """Handles the `DESCRIBING_SELF` state of the registration conversation."""
    query = update.callback_query

    await query.answer()
    await query.edit_message_text(
        "To get started, please provide your full name.\n\n<b>Example</b>: Hirut Atlaw",
        parse_mode=ParseMode.HTML,
    )

    return ASK_NAME


async def ask_for_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_NAME` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("full_name")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if " " not in user_input:
            text = (
                "Looks like you're missing a space! Please enter "
                "your first and last name separated by a space."
            )
        elif not user_input.replace(" ", "").isalpha():
            text = "Names can only have letters. Please remove any special characters or numbers."
        elif len(user_input.split()) != 2:
            text = "Just two names, please! Enter your first and last name separated by a space."
        else:
            text = (
                "Hmm, there seems to be an issue with your name "
                "format. Please try entering your full name again"
            )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["first_name"] = match.group(1).capitalize()
    conv_data["last_name"] = match.group(2).capitalize()

    text = (
        "Please enter your phone number with the country code included.\n\n"
        "<b>Example</b>: +251994000000"
    )
    await message.reply_html(text)

    return ASK_PHONE_1


async def ask_for_phone_1(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_PHONE_1` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("phone_1")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if not user_input.startswith("+251"):
            text = (
                "Phone numbers need a country code. Please "
                "start with <b>+251</b> and enter your full number."
            )
        else:
            text = (
                "Hmm, there seems to be an issue with your phone "
                "number format. Please try entering it again."
            )
        await message.reply_html(text, do_quote=True)
        return

    conv_data["phone_1"] = match.string

    text = (
        "If you have a second phone number for contact purposes, "
        "please enter it below. Otherwise, use /skip to proceed."
    )
    await message.reply_text(text)

    return ASK_PHONE_2


async def ask_for_phone_2(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_PHONE_2` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("phone_2")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if not user_input.startswith("+251"):
            text = (
                "Phone numbers need a country code. Please "
                "start with <b>+251</b> and enter your full number."
            )
        else:
            text = (
                "Hmm, there seems to be an issue with your phone "
                "number format. Please try entering it again."
            )
        await message.reply_html(text, do_quote=True)
        return

    if user_input == conv_data["phone_1"]:
        text = (
            "Looks like both phone numbers are identical. "
            "Please enter a different phone number for Phone 2."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["phone_2"] = match.string

    await message.reply_html("Please enter your email.\n\n<b>Example</b>: example@domain.com")

    return ASK_EMAIL


async def skip_phone_2(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Skip secondary phone number input in registration."""
    message = update.message
    conv_data = context.user_data["registration_data"]

    conv_data["phone_2"] = FIELD_NOT_PROVIDED

    await message.reply_html("Please enter your email.\n\n<b>Example</b>: example@domain.com")

    return ASK_EMAIL


async def ask_for_email(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_EMAIL` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("email")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = "That doesn't seem like a valid email address. Please double-check and try again."
        await message.reply_text(text, do_quote=True)
        return

    conv_data["email"] = match.string

    reply_keyboard = [["Male", "Female"]]
    reply_markup = ReplyKeyboardMarkup(
        keyboard=reply_keyboard,
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Male or Female",
    )
    await message.reply_text(
        "What's your gender identity? (Choose from buttons below)",
        reply_markup=reply_markup,
    )

    return ASK_GENDER


async def ask_for_gender(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_GENDER` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("gender")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = "Please select your gender from the available options."
        await message.reply_text(text, do_quote=True)
        return

    conv_data["gender"] = match.string

    await message.reply_html(
        "Please enter your age in <code>YYYY-MM-DD</code> format.\n\n<b>Example</b>: 1997-06-22",
        reply_markup=ReplyKeyboardRemove(),
    )

    return ASK_DATE_OF_BIRTH


async def ask_for_date_of_birth(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
    """Handles the `ASK_DATE_OF_BIRTH` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("date_of_birth")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if not user_input.isdigit():
            text = (
                "It looks like you entered something besides numbers. Please "
                "enter your date of birth in <code>YYYY-MM-DD</code> format."
            )
        else:
            text = (
                "Hmm, that date format doesn't seem quite right. Please "
                "enter your date of birth in <code>YYYY-MM-DD</code> format."
            )
        await message.reply_html(text, do_quote=True)
        return

    current_date = datetime.date.today()
    year, month, day = map(int, user_input.split("-"))

    try:
        tutor_dob = datetime.date(year, month, day)
    except ValueError:
        text = (
            "There was an issue with the format of your age. Please "
            "enter your date of birth in <code>YYYY-MM-DD</code> format."
        )
        await message.reply_html(text, do_quote=True)
        return

    tutor_age = (
        current_date.year
        - tutor_dob.year
        - ((current_date.month, current_date.day) < (tutor_dob.month, tutor_dob.day))
    )

    if int(tutor_age) < 18:
        text = (
            "To register as a tutor, you must be 18 years "
            "old or older. Please enter a valid date of birth."
        )
        await message.reply_text(text, do_quote=True)
        return
    if int(tutor_age) > 120:
        text = "The entered date of birth seems unlikely. Please enter a valid date of birth."
        await message.reply_text(text, do_quote=True)
        return

    conv_data["date_of_birth"] = match.string

    await message.reply_html("Please enter your current location.\n\n<b>Example</b>: Ayat")

    return ASK_LOCATION


async def ask_for_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_LOCATION` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("location")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = "Hmm, we couldn't recognize that location. Please try entering a city or region."
        await message.reply_text(text, do_quote=True)
        return

    conv_data["location"] = match.string

    text = (
        "If you reside in a dormitory, please provide your "
        "dormitory details below. Otherwise, use /skip to proceed.\n\n"
        "<b>Example</b>: 6 killo"
    )
    await message.reply_html(text)

    return ASK_DORMITORY


async def ask_for_dormitory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_DORMITORY` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("dormitory")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input) > 50:
            text = "The dormitory name seems a bit long! Please keep it under 50 characters."
        else:
            text = (
                "We couldn't recognize that dormitory name. "
                "Please try entering a valid dormitory name."
            )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["dormitory"] = match.string

    text = (
        "Where can you comfortably tutor students? Enter "
        "comma-separated common names of locations near you, "
        "within a reasonable taxi ride from Mexico-Bole, Addis Ababa.\n\n"
        "<b>Example</b>: Tulu Dimtu, Kilinto, Kaliti"
    )
    await message.reply_html(text)

    return ASK_TUTORING_LOCATIONS


async def skip_dormitory(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Skip dormitory information input in registration."""
    message = update.message
    conv_data = context.user_data["registration_data"]

    conv_data["dormitory"] = FIELD_NOT_PROVIDED

    text = (
        "Where can you comfortably tutor students? Enter "
        "comma-separated common names of locations near you, "
        "within a reasonable taxi ride from Mexico-Bole, Addis Ababa.\n\n"
        "<b>Example</b>: Tulu Dimtu, Kilinto, Kaliti"
    )
    await message.reply_html(text)

    return ASK_TUTORING_LOCATIONS


async def ask_for_tutoring_locations(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
    """Handles the `ASK_TUTORING_LOCATIONS` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("tutoring_locations")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "The tutoring location seems to be formatted incorrectly. "
            "Please separate each location using commas."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["tutoring_locations"] = match.string

    text = "What's your current academic status? (Choose from buttons below)"
    reply_keyboard = [
        ["College Student", "Teacher"],
        ["Graduate", "Postgraduate"],
    ]
    reply_markup = ReplyKeyboardMarkup(
        reply_keyboard, resize_keyboard=True, one_time_keyboard=True
    )
    await message.reply_text(text, reply_markup=reply_markup)

    return ASK_ACADAMIC_STATUS


async def ask_for_acadamic_status(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
    """Handles the `ASK_ACADAMIC_STATUS` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("acadamic_status")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = "Please select your academic status from the available options."
        await message.reply_text(text, do_quote=True)
        return

    conv_data["acadamic_status"] = match.string

    await message.reply_html(
        "What's your CGPA (GPA)?\n\n<b>Example</b>: 3.7", reply_markup=ReplyKeyboardRemove()
    )

    return ASK_CGPA


async def ask_for_cgpa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_CGPA` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("cgpa")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "The CGPA seems to be outside the valid range. "
            "Please enter a CGPA between 1.0 and 4.0."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["cgpa"] = float(match.string)

    await message.reply_html(
        "What's your field of study (major)?\n\n<b>Example</b>: Computer Science"
    )

    return ASK_FIELD_OF_STUDY


async def ask_for_field_of_study(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
    """Handles the `ASK_FIELD_OF_STUDY` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("field_of_study")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input) > 50:
            text = "The field of study seems a bit long! Please keep it under 50 characters."
        else:
            text = "We couldn't recognize that field of study. Please try entering a valid field."
        await message.reply_text(text, do_quote=True)
        return

    conv_data["field_of_study"] = match.string

    text = (
        "Please enter the name of the college you "
        "are currently attending or have attended.\n\n"
        "<b>Example</b>: Ambo University"
    )
    await message.reply_html(text)

    return ASK_COLLEGE


async def ask_for_college(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_COLLEGE` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("college")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input) > 50:
            text = "The college name seems a bit long! Please keep it under 50 characters."
        else:
            text = (
                "Hmm, we couldn't recognize that college name "
                "Please try entering your college name again."
            )

        await message.reply_text(text, do_quote=True)
        return

    conv_data["college"] = match.string

    text = (
        "What grade levels are you comfortable tutoring? Enter comma-separated values between KG "
        "and 12.\n\n<b>Examples</b>:\n"
        "• 10, 11, 12: (Grades 10, 11, and 12)\n"
        "• KG, 4: (Kindergarten and Grade 4)"
    )
    await message.reply_html(text)

    return ASK_TUTORING_GRADE_LEVELS


async def ask_for_tutoring_grade_levels(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
    """Handles the `ASK_TUTORING_GRADE_LEVELS` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("tutoring_grade_levels")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = "The grade levels seem to be formatted incorrectly. Please try entering it again."
        await message.reply_text(text, do_quote=True)
        return

    conv_data["tutoring_grade_levels"] = match.string

    text = (
        "What subjects are you comfortable tutoring? (Enter comma-separated values)\n\n"
        "<b>Examples</b>:\n"
        "• Maths, Physics\n"
        "• Natural Science\n"
        "• Geography"
    )
    await message.reply_html(text)

    return ASK_TUTORING_SUBJECTS


async def ask_for_tutoring_subjects(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
    """Handles the `ASK_TUTORING_SUBJECTS` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("tutoring_subjects")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "The subjects seem to be formatted incorrectly. "
            "Please separate each subject by a comma."
        )
        await message.reply_text(text, do_quote=True)
        return

    conv_data["tutoring_subjects"] = user_input

    text = (
        "In case of emergency, who can we contact? "
        "Enter the details in the following format:\n"
        "<code>Name | Relation | Phone Number</code>\n\n"
        "<b>Example</b>: Girum Haile | Uncle | +251994000000"
    )
    await message.reply_html(text)

    return ASK_EMERGENCY_CONTACT_INFO


async def ask_for_emergency_contact_info(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
    """Handles the `ASK_EMERGENCY_CONTACT_INFO` state of the registration conversation."""
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registration_data"]

    pattern = get_validator_pattern("emergency_contact_info")
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        text = (
            "The emergency contact information seems to be missing some details. Please "
            "enter it in this format:\n<code>Name | Relationship | Phone Number</code>"
        )
        await message.reply_html(text, do_quote=True)
        return

    if match.group(4) in (conv_data["phone_1"], conv_data["phone_2"]):
        text = (
            "Looks like the emergency contact phone number matches one of your phone numbers. "
            "Please provide a different phone number for your emergency contact."
        )
        await message.reply_text(text, do_quote=message.build_reply_arguments(match.group(4)))
        return

    conv_data["emergency_contact_info"] = {
        "firstName": match.group(1).capitalize(),
        "lastName": match.group(2).capitalize(),
        "relation": match.group(3).capitalize(),
        "phone": match.group(4),
    }
    conv_data["emergency_contact_information"] = user_input

    text = (
        "Tell us about yourself! (500-800 words)\n\n"
        "We'd love to learn more about you beyond grades and qualifications. "
        "Instead of typing an essay, you can upload a file (TXT, PDF, DOCX) "
        "that introduces yourself and your passion for tutoring.\n\n"
        "Here are some things you can cover:\n\n"
        "• <b>Your background</b>: Briefly share your educational journey, "
        "including your high school.\n"
        "• <b>Your skills</b>: Highlight any skills that make you a great tutor, "
        "especially your English proficiency.\n"
        "• <b>Your teaching philosophy</b>: What's your approach to teaching and "
        "motivating students?\n\n"
        "Feel free to include any other details you think would be helpful for us to know!\n\n"
        "<b>Allowed file formats</b>: TXT, PDF, DOCX\n"
        "<b>Maximum file size</b>: 10MB"
    )
    await message.reply_html(text)

    return ASK_ESSAY


async def ask_for_essay(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Handles the `ASK_ESSAY` state of the registration conversation."""
    message = update.message
    conv_data = context.user_data["registration_data"]

    essay_text = await extract_essay_text(update, context)
    if essay_text is None:
        return

    conv_data["essay"] = essay_text

    @wait(randomize=True, sleep=3)
    async def show_confirmation_message(_, __, conv_data: Dict[str, Any]) -> None:
        """Displays a confirmation message with the user's information."""
        # Filter conv_data to exclude tutor_id and username
        filtered_data = {
            key: value for key, value in conv_data.items() if key not in ["tutor_id", "username"]
        }
        sep = "_" * 35
        text = (
            f"This is the information you have shared with us:"
            f"\n\n<b>{sep}</b>\n\n{format_tutor_data(filtered_data)}\n\n<b>{sep}</b>\n\n"
            "🔍 Please review the information provided. If everthing is correct, press "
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

    # Display confirmation message
    await show_confirmation_message(update, context, conv_data)

    return END_DESCRIBING


async def restart_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Restarts the conversation flow and clears user-provided data."""
    query = update.callback_query
    conv_data = cast(Dict[str, Any], context.user_data["registration_data"])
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
    await query.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup)

    return DESCRIBING_SELF


@wait("Validating Credentials...", sleep=2)
@typing
async def validate_credentials(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Union[int, str]:
    """Validates and prepares tutor data from conversation data."""
    query = update.callback_query
    user = update.effective_user
    chat = update.effective_chat
    conv_data = context.user_data["registration_data"]

    await query.answer()
    await query.edit_message_reply_markup(None)

    async def finalize_credentials(conv_data: Dict[str, Any]) -> None:
        """
        Finalizes tutor registration by storing data, setting notification preferences,
        and prompting the user to select notification methods.
        """
        await register_tutor(conv_data)

        text = (
            "Get notified about job openings!\n\n"
            "Choose how you'd like to receive alerts for new tutoring opportunities:"
        )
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
        await context.bot.send_message(chat.id, text=text, reply_markup=reply_markup)

    set_optional_field = lambda field: None if field == FIELD_NOT_PROVIDED else field
    split_items = lambda items: [
        item.strip() for item in cast(str, items).strip().split(",") if item
    ]

    # Prepare final tutor data
    conv_data["tutor_id"] = user.id
    conv_data["username"] = user.username
    conv_data["dormitory"] = set_optional_field(conv_data["dormitory"])
    conv_data["phone_2"] = set_optional_field(conv_data["phone_2"])
    conv_data["phones"] = [conv_data["phone_1"], conv_data["phone_2"]]
    conv_data["gender"] = conv_data["gender"]
    conv_data["tutoring_locations"] = split_items(conv_data["tutoring_locations"])
    conv_data["tutoring_grade_levels"] = split_items(conv_data["tutoring_grade_levels"])
    conv_data["tutoring_subjects"] = split_items(conv_data["tutoring_subjects"])
    conv_data["notification_preferences"] = {"telegram": True, "sms": False}

    # Check for unique fields
    is_unique = await check_unique_fields(conv_data)
    if not is_unique:
        text = (
            "Heads up! We might have a duplicate.\n\n"
            "It looks like the phone number(s) or email address you provided "
            "might already be associated with another tutor account.\n\n"
            "Here's what you can do:\n\n"
            "Double-check your information: Please review your details carefully for any typos. "
            "Need help? If you're sure the information is correct or need further assistance, "
            f"reach out to our {username_link(SUPPORT_GROUP_USERNAME, "support team")}.\n\n"
            "Thank you for your understanding!"
        )
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton("Got it!", callback_data="DELETE_ONCLICK")
        )
        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
        return END

    # Finalize registration process
    await finalize_credentials(conv_data)

    return SETUP_NOTIFICATIONS


async def setup_notifications(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[int]:
    """Sets up notification preferences for a newly registered tutor."""
    query = update.callback_query
    user = update.effective_user
    chat = update.effective_chat
    conv_data = cast(Dict[str, Any], context.user_data["registration_data"])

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
        "Done",
        callback_data=f"SETUP_NOTIFICATIONS done_{user.id}",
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

        await update_tutor_field(user_id, "notificationPreferences", cbd_state)
        if is_selection_made:
            cast(Dict[str, bool], conv_data["current_cbd_state"]).clear()

        await query.edit_message_text(
            "✅ Your <b>notification setting</b> has been successfully updated!",
            parse_mode=ParseMode.HTML,
        )

        @wait("⌛️ Finalizing your registration...  We'll notify you once it's complete.", sleep=5)
        async def send_registration_congrats(
            _: Update, context: ContextTypes.DEFAULT_TYPE
        ) -> None:
            """Sends a congratulations message to the newly registered tutor."""
            text = (
                f"🎉 <b>Congratulations, {user.first_name}!\n\n"
                "You have successfully completed your tutor registration process.</b>"
            )

            try:
                party_popper_effect_id = 5046509860389126442
                await context.bot.send_message(
                    chat.id,
                    text=text,
                    parse_mode=ParseMode.HTML,
                    message_effect_id=party_popper_effect_id,
                )
            except TelegramError:
                # Effect ID is invalid, resend the message without the effect ID
                await context.bot.send_message(chat.id, text=text, parse_mode=ParseMode.HTML)

        # Send congratulations message
        await send_registration_congrats(update, context)

        return END

    cbd_state[cbd] = not cbd_state[cbd]
    conv_data["current_cbd_state"] = cbd_state

    try:
        await query.edit_message_reply_markup(reply_markup=get_markup(cbd_state))
    except BadRequest as exc:
        # Ignore clicks too fast, but raise other exceptions
        if "Message is not modified" not in exc.message:
            raise exc


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Cancels the ongoing registration conversation and clears user-provided data."""
    message = update.message
    conv_data = cast(Dict[str, Any], context.user_data["registration_data"])
    conv_data.clear()

    await message.reply_text("Alright, registration canceled. See you next time!")

    return END


registeration_conv_handler = ConversationHandler(
    entry_points=[CommandHandler("register", register)],
    states={
        DESCRIBING_SELF: [
            CallbackQueryHandler(describing_self, pattern="^" + str(START_CONVERSATION) + "$")
        ],
        ASK_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_name)],
        ASK_PHONE_1: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_phone_1)],
        ASK_PHONE_2: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_phone_2),
            CommandHandler("skip", skip_phone_2),
        ],
        ASK_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_email)],
        ASK_GENDER: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_gender)],
        ASK_DATE_OF_BIRTH: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_date_of_birth)
        ],
        ASK_LOCATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_location)],
        ASK_DORMITORY: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_dormitory),
            CommandHandler("skip", skip_dormitory),
        ],
        ASK_TUTORING_LOCATIONS: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_tutoring_locations)
        ],
        ASK_ACADAMIC_STATUS: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_acadamic_status)
        ],
        ASK_CGPA: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_cgpa)],
        ASK_FIELD_OF_STUDY: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_field_of_study)
        ],
        ASK_COLLEGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_college)],
        ASK_TUTORING_GRADE_LEVELS: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_tutoring_grade_levels)
        ],
        ASK_TUTORING_SUBJECTS: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_tutoring_subjects)
        ],
        ASK_EMERGENCY_CONTACT_INFO: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_emergency_contact_info)
        ],
        ASK_ESSAY: [
            MessageHandler(
                filters.TEXT & ~filters.COMMAND | filters.Document.ALL | filters.PHOTO,
                ask_for_essay,
            )
        ],
        END_DESCRIBING: [
            CallbackQueryHandler(
                restart_conversation, pattern="^" + str(RESTART_CONVERSATION) + "$"
            ),
            CallbackQueryHandler(
                validate_credentials, pattern="^" + str(VALIDATE_CREDENTIALS) + "$"
            ),
        ],
        SETUP_NOTIFICATIONS: [
            CallbackQueryHandler(setup_notifications, pattern="^SETUP_NOTIFICATIONS")
        ],
    },
    fallbacks=[CommandHandler("cancel", cancel)],
    name="registration_conv",
)
