import re
import datetime
import html
from typing import Any, Dict, Match, cast

from telegram import (
    Update,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    LinkPreviewOptions,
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

from components.core.functions.dbfunctions import (
    check_unique_fields,
    get_tutor,
    register_tutor,
    update_tutor_field,
)

from components.utils.constants import FIELD_VALIDATORS
from components.core.functions.decorators import typing, wait
from components.utils.util import truncate_str
from components.utils.constants import SUPPORT_GROUP_CHAT_ID
from components.utils.keyboard import build_checkbox_menu


END = ConversationHandler.END
(
    START_OVER,
    START_CONVERSATION,
    RESTART_CONVERSATION,
    DESCRIBING_SELF,
    END_DESCRIBING,
    VALIDATE_CREDENTIALS,
    SETUP_NOTIFICATIONS,
) = map(chr, range(7))
(
    ASK_NAME,
    ASK_GENDER,
    ASK_DOB,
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
) = map(chr, range(9, 26))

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
        key = key.upper() if key == "cgpa" else key.title().replace('_', ' ')
        if isinstance(value, (str, int, float)) and not isinstance(value, bool):
            facts.append(f"<b>{key}</b>: {value}")

    return "\n\n".join(facts)

async def register(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Register a tutor through an interactive conversation, collecting necessary information."""
    message = update.message
    user = update.effective_user
    conv_data = cast(
        Dict[str, Any],
        context.user_data.setdefault("registeration_conv", {}),
    )
    
    # Check if the user is already registered
    # Note: This is replaced by the line below until bot persistence is implemented
    # if context.user_data.get("is_registered"):
    if (await get_tutor(user.id)):
        await message.reply_text(
            "You have already registered. If you wish to edit your "
            "profile, please use the /settings command."
        )
        return END

    support_group_chat = await context.bot.get_chat(SUPPORT_GROUP_CHAT_ID)
    
    reply_markup = InlineKeyboardMarkup.from_button(
        InlineKeyboardButton(text="🚀 Start", callback_data=str(START_CONVERSATION))
    )
    if not conv_data.get(START_OVER):
        text = (
            f"Hi {user.first_name}! Let's get to you know better! "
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
            "any details before finalizing. Your data privacy and accuracy are important to us!\n\n"
            "When you're ready to get started, simply click the <b>Start</b> button below. Alternatively, "
            "if you wish to cancel the conversation, feel free to use the command <b>/cancel</b>\n\n"
            "Please don't hesitate to ask for clarification or assistance at any point during the process. "
            f'We are <b><a href="{support_group_chat.link}">here</a></b> to guide you every step of the way.'   
        )
        await message.reply_text(
            text=text,
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
            reply_markup=reply_markup,
        )
    else:
        text = (
            "Don't worry at all! I'm here to help "
            "you get everything right. <strong>Make sure you "
            "provide your information accurately this time.</strong>"
        )
        query = update.callback_query
        await query.answer()
        await query.edit_message_text(
            text=text,
            parse_mode=ParseMode.HTML,
            reply_markup=reply_markup,
        )

    conv_data[START_OVER] = False
    return DESCRIBING_SELF

async def describing_self(update: Update, _: ContextTypes.DEFAULT_TYPE) -> str:
    query = update.callback_query

    text = (
        "To get started, could you please provide me with your full name "
        "as it appears on official documents?"
    )
    await query.answer()
    await query.edit_message_text(text)

    return ASK_NAME

async def ask_for_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["name"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your name. Please "
                "enter both your first and last name."
            )
        elif " " not in user_input:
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
        await message.reply_text(text)
        return

    conv_data["first_name"] = match.group(1).capitalize()
    conv_data["last_name"] = match.group(2).capitalize()

    reply_keyboard = [["Male", "Female"]]
    await message.reply_text(
        "Please select your gender:",
        reply_markup=ReplyKeyboardMarkup(
            reply_keyboard,
            resize_keyboard=True,
            one_time_keyboard=True,
            input_field_placeholder="Male or Female"
        ),
    )

    return ASK_GENDER

async def ask_for_gender(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    conv_data = context.user_data["registeration_conv"]
    gender = {
        "Male": "M",
        "Female": "F",
    }[message.text]

    conv_data["gender"] = gender
    await message.reply_text(
        "Please enter your age in YYYY-MM-DD format:",
        reply_markup=ReplyKeyboardRemove(),
    )

    return ASK_DOB

async def ask_for_dob(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    pattern = FIELD_VALIDATORS["dob"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your age. Please "
                "enter your age as a positive integer."
            )
        elif not user_input.isdigit():
            text = (
                "Invalid input. Please provide your date of birth in YYYY-MM-DD format."
            )
        else:
            text = (
                "There was an issue with the format of your age. "
                "Please enter your date of birth in YYYY-MM-DD format."
            )
        await message.reply_text(text)
        return
    
    today = datetime.date.today()
    year, month, day = map(int, user_input.split('-'))
    tutor_dob = datetime.date(year, month, day)
    tutor_age = today.year - tutor_dob.year - ((today.month, today.day) < (tutor_dob.month, tutor_dob.day))
   
    if int(tutor_age) < 18:
        text = (
            "You must be at least 18 years old to "
            "proceed. Please provide a valid age."
        )
        await message.reply_text(text)
        return
    elif int(tutor_age) > 120:
        text = (
            "Please provide a valid age below 120 years."
        )
        await message.reply_text(text)
        return

    conv_data["dob"] = match.string
    
    await message.reply_html(
        "Please enter your phone number with the country code included."
    )

    return ASK_PHONE_1

async def ask_for_phone_1(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["phone"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your phone number. Please enter "
                "a valid phone number with the country code included."
            )
        elif not user_input.startswith("+251"):
            text = (
                "Invalid phone number format. Make sure "
                "it starts with the country code (+251)."
            )
        else:
            text = (
                "There was an issue with the format of your phone "
                "number. Please provide a valid phone number."
            )
        await message.reply_text(text)
        return
    
    conv_data["phone_1"] = match.string

    await message.reply_text(
        "If you have a second phone number for contact purposes, "
        "please enter it below as an alternative contact method:"
    )

    return ASK_PHONE_2

async def ask_for_phone_2(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["phone"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your phone number. Please enter "
                "a valid phone number with the country code included."
            )
        elif not user_input.startswith("+251"):
            text = (
                "Invalid phone number format. Make sure "
                "it starts with the country code (+251)."
            )
        else:
            text = (
                "There was an issue with the format of your phone "
                "number. Please provide a valid phone number."
            )
        await message.reply_text(text)
        return
    
    if user_input == conv_data["phone_1"]:
        text = (
            "Phone 2 cannot be the same as Phone 1. "
            "Please provide distinct phone numbers."
        )
        await message.reply_text(text)
        return

    conv_data["phone_2"] = match.string

    await message.reply_text("Please enter your email:")

    return ASK_EMAIL

async def ask_for_email(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["email"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your email address. "
                "Please enter a valid email address."
            )
        else:
            text = (
                "Invalid email address format. Please enter a valid email address."
            )
        await message.reply_text(text)
        return

    conv_data["email"] = match.string

    await message.reply_text("Please enter your current location:")
    
    return ASK_LOCATION

async def ask_for_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    if len(user_input.strip()) == 0:
        text = (
            "You didn't provide your location. "
            "Please enter a valid location details."
        )
        await message.reply_text(text)
        return
    
    conv_data["location"] = user_input

    reply_keyboard = [
        ["I don't live in a dormitory."],
    ]
    await message.reply_text(
        "If you reside in a dormitory, provide the "
        "name or the details of your dormitory. This information helps "
        "us match you with relevant job opportunities based on your location.",
        reply_markup=ReplyKeyboardMarkup(
            reply_keyboard, resize_keyboard=True, one_time_keyboard=True,
        ),
    )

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
        await message.reply_text(text)
        return

    if user_input == "I don't live in a dormitory.":
        conv_data["dormitory"] = "Not using"
    else:
        conv_data["dormitory"] = user_input

    await message.reply_html(
        "Please enter the names of places near you where you "
        "can easily provide tutoring. These locations should "
        "be within a distance that's not more than one taxi "
        "ride away in terms of both distance and cost from "
        "Mexico-Bole in Addis Ababa. Proivded the names by "
        "their common name for easier identification.\n"
        "e.g, <b>Tulu Dimtu, Kilinto, Kaliti</b>",
        reply_markup=ReplyKeyboardRemove(),
    )

    return ASK_TUTORING_LOCATIONS

async def ask_for_tutoring_locations(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["tutoring_locations"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your tutoring locations. Please "
                "enter your tutoring locations separated by commas."
            )
        else:
            text = (
                "Invalid tutoring locations format. Please separate each location by a comma."
            )
        await message.reply_text(text)
        return

    conv_data["tutoring_locations"] = match.string

    reply_keyboard = [
        ["College Student", "Teacher"],
        ["Graduate", "Postgraduate"],
    ]
    await message.reply_text(
        "Select one of the following options that best "
        "describes your current acadamic status. This "
        "information helps us understand your background "
        "and expertise in tutoring.",
        reply_markup=ReplyKeyboardMarkup(
            reply_keyboard, resize_keyboard=True, one_time_keyboard=True
        ),
    )

    return ASK_ACADAMIC_STATUS

async def ask_for_acadamic_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    conv_data["acadamic_status"] = user_input

    await message.reply_html(
        "If you have't graduated yet, please share your "
        "Cumulative Grade Point Average (CGPA) so far. This "
        "helps us understand your academic achivements and "
        "qualifications for tutoring opportunities.\n"
        "e.g, <b>3.6</b>",
        reply_markup=ReplyKeyboardRemove(),
    )

    return ASK_CGPA

async def ask_for_cgpa(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["cgpa"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your CGPA. "
                "Please enter your CGPA between 1 and 4."
            )
        else:
            text = (
                "Invalid CGPA format. Please enter a valid CGPA between 1 and 4."
            )
        await message.reply_text(text)
        return
    
    conv_data["cgpa"] = float(match.string)

    await message.reply_html(
       "Please specify your field of study or major. "
       "This helps us match you with tutoring opportunities "
       "that align with your acadamic background and expertise.\n"
       "e.g, <b>Software Engineering</b>"
    )

    return ASK_FIELD_OF_STUDY

async def ask_for_field_of_study(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    if len(user_input.strip()) == 0:
        text = (
            "You didn't provide your field of study. "
            "Please enter your field of study using "
            "alphabetic characters, spaces, and hyphens."
        )
        await message.reply_text(text)
        return
    elif len(user_input) > 50:
        text = (
            "Field of study is too long. Please provide a "
            "field of study with fewer than 50 characters."
        )
        await message.reply_text(text)
        return
    
    await message.reply_html(
       "Please enter the name of the college you "
       "are currently attending or have attended.\n"
       "e.g, <b>Ambo University</b>"
    )

    conv_data["field_of_study"] = user_input

    return ASK_COLLEGE

async def ask_for_college(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    if len(user_input.strip()) == 0:
        text = (
            "You didn't provide your college name. "
            "Please provide your college name."
        )
        await message.reply_text(text)
        return
    elif len(user_input) > 50:
        text = (
            "College name is too long. Please provide a "
            "field of study with fewer than 50 characters."
        )
        await message.reply_text(text)
        return

    conv_data["college"] = user_input

    await message.reply_html(
       "Please indicate the grade levels you're interested in tutoring.\n"
       "e.g, <b>11-12</b> or <b>KG-4</b> or <b>5-6, 9-10</b>"
    )

    return ASK_TUTORING_GRADE_LEVELS

async def ask_for_tutoring_grade_levels(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]
    
    pattern = FIELD_VALIDATORS["tutoring_grade_levels"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your tutoring grade levels. Please "
                "enter your tutoring grade levels separated by commas."
            )
        else:
            text = (
                "Invalid tutoring grade levels format. Please "
                "enter each grade level in the correct format."
            )
        await message.reply_text(text)
        return

    conv_data["tutoring_grade_levels"] = match.string

    await message.reply_html(
       "Please list the subjects you excel in or are proficient at tutoring.\n"
       "e.g, <b>Natural Science</b> or <b>History</b> or <b>Maths, Physics</b>",
    )

    return ASK_TUTORING_SUBJECTS

async def ask_for_tutoring_subjects(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["tutoring_subjects"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide your tutoring subjects. Please "
                "enter your tutoring subjects separated by commas."
            )
        else:
            text = (
                "Invalid tutoring subjects format. Please separate each subject by a comma."
            )
        await message.reply_text(text)
        return

    conv_data["tutoring_subjects"] = user_input

    await message.reply_html(
       "Please provide the contact information a person who "
       "can be reached on your behalf in case of emergency. "
       "Enter the details in the following format:\n"
       "<code>Name of the person | Relation | Phone number</code>\n"
       "e.g, <b>Girum Haile | Uncle | +251994000000</b>"
    )

    return ASK_EMERGENCY_CONTACT_INFO

async def ask_for_emergency_contact_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    pattern = FIELD_VALIDATORS["emergency_contact_info"]
    match = cast(Match[str], re.match(pattern, user_input))
    if not match:
        if len(user_input.strip()) == 0:
            text = (
                "You didn't provide the emergency contact information. "
                "Please enter it in the specified format."
            )
        else:
            text = (
                "Invalid format for emergency contact information. Please follow "
                "the format: <code>Name of the person | Relation | Phone number</code>"
            )
        await message.reply_html(text)
        return

    if (
        user_input.split(" | ")[-1] == conv_data["phone_1"]
        or user_input.split(" | ")[-1] == conv_data["phone_2"]
    ):
        text = (
            "The emergency contact phone number cannot "
            "be the same as your Phone 1 or Phone 2."
        )
        await message.reply_text(text)
        return

    conv_data["emergency_contact_info"] = {
        "first_name": match.group(1).capitalize(),
        "last_name": match.group(2).capitalize(),
        "relation": match.group(3).capitalize(),
        "phone": match.group(4),
    }
    conv_data["emergency_contact_information"] = message.text

    await message.reply_html(
       "You've almost completed the registration process! "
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

    return ASK_SELF_INTRODUCTION_ESSAY

async def ask_for_self_introduction_essay(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    message = update.message
    user_input = message.text
    conv_data = context.user_data["registeration_conv"]

    word_count = len(user_input.split())
    if word_count < 500:
        text = (
            "Your self-introduction essay is too short. "
            "Please provide more details."
        )
        await message.reply_text(text)
        return
    elif word_count > 800:
        text = (
            "Your self-introduction essay is too long. "
            "Please limit your essay to 800 words."
        )
        await message.reply_text(text)
        return

    conv_data["self_introduction_essay"] = [user_input]

    reply_markup = InlineKeyboardMarkup.from_column(
        [
            InlineKeyboardButton("🔄 Restart", callback_data=str(START_OVER)),
            InlineKeyboardButton("▶ Continue", callback_data=str(VALIDATE_CREDENTIALS)),
        ]
    )
    await message.reply_html(
       f"This is the information you have shared with me:\n\n___\n\n"
       f"{format_credentials(conv_data)}\n\n___\n\n"
       f"🔍 Please review the information provided. If everthing is correct, press "
       "<b>Contniue</b> to proceed. If you need to make changes or start over, "
       "press <b>Restart</b> to return to the beginning of the conversation.",
       reply_markup=reply_markup,
    )

    return END_DESCRIBING

async def restart_conv(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Restart a conversation."""
    conv_data = context.user_data["registeration_conv"]
    conv_data[START_OVER] = True
    
    await register(update, context)
    
    return RESTART_CONVERSATION

@wait("Validating Credentials...")
@typing
async def validate_credentials(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Validate tutor credentials and update tutor data."""
    query = update.callback_query
    user = query.from_user
    
    await query.answer()
    await query.edit_message_reply_markup(None)

    conv_data = context.user_data["registeration_conv"]
    
    async def finalize_credentials(conv_data: Dict[str, Any]) -> None:
        """Finalize the credentials for a tutor and sets the registration status."""        
        await register_tutor(conv_data)
        
        # Temporarily commenting out the line below until bot persistence is implemented
        # context.user_data["is_registered"] = True 
        
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="🎉 Congratulations! You've been registered as a tutor with us.",
        )

        cbd_state = cast(Dict[str, bool], conv_data["notification_preferences"])
        cbd_text = {data: data.upper() if data == "sms" else data.title() for data in cbd_state}

        footer_button = InlineKeyboardButton(
            "Done", callback_data=f"SETUP_NOTIFICATIONS done_{user.id}",
        )
        reply_markup = build_checkbox_menu(
            cbd_state, cbd_text, "SETUP_NOTIFICATIONS", footer_buttons=footer_button
        )

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=(
                "Now, let's set up how you'd like to receive job post notifications. "
                "Please select your preferred notification method:"
            ),
            reply_markup=reply_markup,
        )

    conv_data["tutor_id"] = update.effective_user.id
    conv_data["tg_username"] = update.effective_user.username
    conv_data["dormitory"] = None if conv_data["dormitory"] == "Not using" else conv_data["dormitory"]
    conv_data["phone"] = [conv_data["phone_1"], conv_data["phone_2"]]
    conv_data["tutoring_locations"] = cast(str, conv_data["tutoring_locations"]).split(", ")
    conv_data["tutoring_grade_levels"] = cast(str, conv_data["tutoring_grade_levels"]).split(", ")
    conv_data["tutoring_subjects"] = cast(str, conv_data["tutoring_subjects"]).split(", ")
    conv_data["self_introduction_essay"] = conv_data["self_introduction_essay"][0]
    conv_data["notification_preferences"] = {
            "telegram": True,
            "sms": False,
        }
    
    is_unique = await check_unique_fields(conv_data)
    if not is_unique:
        support_group_chat = await context.bot.get_chat(SUPPORT_GROUP_CHAT_ID)
        await query.edit_message_text(
            "Oops! It seems like we already have similar contact information "
            "on file.\n\n"
            "Your provided phone number(s) or email address might already be "
            "associated with another tutor in our database.\n\n"
            "Please verify the accuracy of your details and consider checking "
            "for any typos. If you believe there may have been a mistake or "
            "need further assistance, feel free to reach out to our "
            f'<b><a href="{support_group_chat.link}">Support Team</a></b>\n\n'
            "Thank you for your understanding!",
            parse_mode=ParseMode.HTML,
            link_preview_options=LinkPreviewOptions(is_disabled=True),
        )
        return END
    
    await finalize_credentials(conv_data)
    
    return SETUP_NOTIFICATIONS

async def setup_notifications(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    """
    Sets up notifications for a tutor.
    
    Note:
        - This function uses the same logic as in the `settings.py` file when the tutor wants 
          to manage their notification settings. Here, it is used to set up notification 
          preferences once the registration is finished.
    """
    query = update.callback_query
    user = query.from_user
    conv_data = context.user_data["registeration_conv"]

    await query.answer()
    _, data = query.data.split()

    cbd_state = cast(Dict[str, bool], conv_data["notification_preferences"])
    cbd_text = {data: data.upper() if data == "sms" else data.title() for data in cbd_state}

    footer_button = InlineKeyboardButton(
        "Done", callback_data=f"SETUP_NOTIFICATIONS done_{user.id}",
    )
    get_markup = lambda cbd_state: (
        build_checkbox_menu(cbd_state, cbd_text, "SETUP_NOTIFICATIONS", footer_buttons=footer_button) 
    )

    if data.startswith("done"):
        user_id = int(data.split("_")[-1])
        await update_tutor_field(user_id, "notification_preferences", cbd_state)
        
        await query.answer("👍 Your notification setting has been successfully updated!")
        await query.delete_message()
        
        return END
    else:
        cbd_state[data] = not cbd_state[data]
        await query.edit_message_reply_markup(get_markup(cbd_state))
    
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
            RESTART_CONVERSATION: [
                CallbackQueryHandler(register)
            ],
            DESCRIBING_SELF: [
                CallbackQueryHandler(describing_self, pattern="^" + str(START_CONVERSATION) + "$")
            ],
            ASK_NAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_name)
            ],
            ASK_GENDER: [
                MessageHandler(filters.Regex(FIELD_VALIDATORS["gender"]), ask_for_gender)
            ],
            ASK_DOB: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_dob)
            ],
            ASK_PHONE_1: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_phone_1)
            ],
            ASK_PHONE_2: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_phone_2)
            ],
            ASK_EMAIL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_email)
            ],
            ASK_LOCATION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_location)
            ],
            ASK_DORMITORY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_dormitory)
            ],
            ASK_TUTORING_LOCATIONS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_for_tutoring_locations)
            ],
            ASK_ACADAMIC_STATUS: [
                MessageHandler(filters.Regex(FIELD_VALIDATORS["acadamic_status"]), ask_for_acadamic_status)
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
                CallbackQueryHandler(restart_conv, pattern="^" + str(START_OVER) + "$"),
                CallbackQueryHandler(validate_credentials, pattern="^" + str(VALIDATE_CREDENTIALS) + "$"),
            ],

            SETUP_NOTIFICATIONS: [
                CallbackQueryHandler(setup_notifications, pattern="^" + str(SETUP_NOTIFICATIONS))
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        name="registeration_conv",
)