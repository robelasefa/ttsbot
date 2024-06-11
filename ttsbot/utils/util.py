import datetime
import html
import logging
import os
from typing import Any, Dict, List, Optional, Pattern

from docx import Document
from pypdf import PdfReader
from telegram import BotCommand, ChatMember, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import BadRequest
from telegram.ext import ApplicationHandlerStop, ContextTypes


from core.functions.database import get_tutor
from utils.constants import (
    ADMIN_USER_CHAT_IDS,
    ERROR_CHANNEL_CHAT_ID,
    FIELD_NOT_PROVIDED,
    FIELD_VALIDATORS,
    JOB_POST_CHANNEL_CHAT_ID,
    JOB_POST_CHANNEL_USERNAME,
)
from utils.decorators import typing, upload_document

logger = logging.getLogger(__name__)


def truncate_str(string: str, max_length: int) -> str:
    """Truncates a given string to a specified maximum length."""
    return (string[:max_length] + "...") if len(string) > max_length else string


def get_dtm_str() -> str:
    """Generates a formatted string representing the current date and time."""
    return datetime.datetime.now().strftime("%Y-%m-%d, %I:%M%p")


def username_link(username: str, name: str) -> str:
    """Creates a Telegram link using username and name."""
    return f'<a href="https://t.me/{username}">{html.escape(name)}</a>'


def clear_callback_data_cache(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Clears the bot's callback data cache."""
    context.bot.callback_data_cache.clear_callback_data()


async def handle_invalid_button(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Informs the user that the button is no longer available."""
    query = update.callback_query

    await query.answer("⚠ Couldn't process this button click", show_alert=True, cache_time=10)


async def delete_message_onclick(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Deletes message containing inline button when the button is clicked."""
    query = update.callback_query

    await query.answer()
    await query.delete_message()


async def terminate_handler(_: Update, __: ContextTypes.DEFAULT_TYPE) -> None:
    """Raises the `ApplicationHandlerStop` exception to halt the current handler."""
    raise ApplicationHandlerStop


def build_command_list(
    private: bool = False,
    admins: bool = False,
) -> List[BotCommand]:
    """
    Generates a list of `BotCommand` objects representing the available commands for the bot.
    """
    base_commands = [
        BotCommand("start", "✨ Start"),
        BotCommand("register", "👨‍🏫 Register"),
        BotCommand("profile", "👤 Profile"),
        BotCommand("settings", "⚙ Settings"),
        BotCommand("help", "❓ Help"),
    ]
    admin_command = [BotCommand("admin", "👨‍💻 Admin")]

    if private and admins:
        return base_commands + admin_command
    elif private:
        return base_commands


async def top_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Performs preliminary checks before processing any update. Acts as a gatekeeper for incoming
    updates, validating them before any other handlers registered in the bot are invoked.
    """
    # Check for updates from error channel and stop processing if needed
    if update.effective_chat and update.effective_chat.id == ERROR_CHANNEL_CHAT_ID:
        await terminate_handler(update, context)

    # Skip checks for admins
    if update.effective_user and update.effective_user.id in ADMIN_USER_CHAT_IDS:
        return

    # Check for private chat and bot maintenance mode
    if (
        update.message
        and update.effective_chat
        and update.effective_chat.type == update.effective_chat.PRIVATE
    ):
        # Check bot maintenance mode
        if context.bot_data.get("bot_under_maintenance", False):
            text = (
                f"<b>{context.bot.first_name}</b> is currently on a break. "
                "Give it a moment and try again later."
            )

            await update.message.reply_html(text)
            await terminate_handler(update, context)

        # Check subscription for non-admin private chats
        try:
            member = await context.bot.get_chat_member(
                chat_id=JOB_POST_CHANNEL_CHAT_ID, user_id=update.effective_user.id
            )
            if not member.status in [
                ChatMember.ADMINISTRATOR,
                ChatMember.OWNER,
                ChatMember.MEMBER,
            ]:
                # User not subscribed, send message and terminate
                reply_markup = InlineKeyboardMarkup.from_button(
                    InlineKeyboardButton(
                        "📢 Join Our Channnel 📢", url=f"https://t.me/{JOB_POST_CHANNEL_USERNAME}"
                    )
                )
                await update.message.reply_text(
                    "To use the bot, please subscribe to our channel first and give it another try.",
                    reply_markup=reply_markup,
                )
                await terminate_handler(update, context)
                return
        except BadRequest as exc:
            if "User not found" not in exc.message:
                raise


async def load_tutor(value: Any, field: str = "tutor_id") -> Dict[str, Any]:
    """
    Loads tutor data from the database and performs data transformations
    to make it more convenient to work with.
    """
    tutor = await get_tutor(value, field)

    # Transform data for a more convenient format
    full_name = f"{tutor['first_name']} {tutor['last_name']}"
    phone_1, phone_2 = tutor["phone_numbers"]
    phone_2 = phone_2 or FIELD_NOT_PROVIDED
    gender = {"M": "Male", "F": "Female"}[tutor["gender"]]
    dormitory = tutor["dormitory"] or FIELD_NOT_PROVIDED
    tutoring_locations = ", ".join(tutor["tutoring_locations"])
    tutoring_grade_levels = ", ".join(tutor["tutoring_grade_levels"])
    tutoring_subjects = ", ".join(tutor["tutoring_subjects"])
    emergency_contact_info = (
        f"{tutor['emergency_contact_info']['first_name']} "
        f"{tutor['emergency_contact_info']['last_name']} | "
        f"{tutor['emergency_contact_info']['relation']} | "
        f"{tutor['emergency_contact_info']['phone']}"
    )

    # Create a dict with transformed data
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
        "essay": tutor["essay"],
        "created_at": tutor["created_at"],
        "updated_at": tutor["updated_at"],
        "job_notifications_sent": tutor["job_notifications_sent"],
        "notification_preferences": tutor["notification_preferences"],
    }

    return {**transformed_data, **original_data}


def get_validator_pattern(field: str) -> Pattern:
    """
    Retrieves the regex pattern associated with the `field`, resolving any aliases if present.
    """
    FIELD_ALIASES = {"emergency_contact_information": "emergency_contact_info"}

    if field in FIELD_VALIDATORS:
        return FIELD_VALIDATORS[field]

    try:
        if field in FIELD_ALIASES:
            resolved_field = FIELD_ALIASES[field]

        if resolved_field in FIELD_VALIDATORS:
            return FIELD_VALIDATORS[resolved_field]
    except UnboundLocalError:
        return ".*"


def format_field_name(field: str) -> str:
    """Formats a field name for display."""
    lowercase_words = {"of"}
    uppercase_words = {"id", "cgpa", "sms"}

    return " ".join(
        (
            word.upper()
            if word in uppercase_words
            else (word.lower() if word in lowercase_words else word.title())
        )
        for word in field.replace("_", " ").split()
    )


def format_tutor_data(tutor_data: Dict[str, Any]) -> str:
    """Formats a dictionary containing tutor data into a user-friendly string."""
    escaped_dict = {}
    for key, value in tutor_data.items():
        if isinstance(value, str):
            escaped_dict[key] = html.escape(value)
        else:
            escaped_dict[key] = value
    escaped_dict["essay"] = truncate_str(escaped_dict["essay"], 200)

    facts = []
    for key, value in escaped_dict.items():
        if isinstance(value, (str, int, float)):
            facts.append(f"• <b>{format_field_name(key)}</b>: {value}")

    return "\n\n".join(facts)


def get_editable_fields() -> List[str]:
    """Returns a list of field names that a user can edit in their profile."""
    # Define editable fields explicitly
    EDITABLE_FIELDS = [
        "full_name",
        "phone_1",
        "phone_2",
        "email",
        "gender",
        "date_of_birth",
        "location",
        "dormitory",
        "tutoring_locations",
        "acadamic_status",
        "cgpa",
        "field_of_study",
        "college",
        "tutoring_grade_levels",
        "tutoring_subjects",
        "emergency_contact_information",
        "essay",
    ]

    return EDITABLE_FIELDS


@typing
async def extract_essay_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """
    Extracts essay text from a Telegram document file.
    Supported file formats: `.txt`, `.pdf`, `.docx`
    """
    message = update.message
    user = message.from_user
    conv_data = context.user_data.setdefault("settings_data", {})

    # Check if text is present or document is missing
    if message.text or not message.document:
        await message.reply_text("Please upload your essay file (TXT, PDF, DOCX).", do_quote=True)
        return

    try:
        # Get file information and download
        file_info = await context.bot.get_file(message.document.file_id)
        file_path = file_info.file_path
        downloaded_file = await file_info.download_to_drive(
            custom_path=f"{user.id}_essay.{file_path.split('.')[-1]}"
        )

        # Validate file format
        if not file_path.endswith((".txt", ".pdf", ".docx")):
            await message.reply_text(
                "Unsupported file format. Please use TXT, PDF, or DOCX.", do_quote=True
            )
            return

        # Validate file size
        file_size = os.stat(downloaded_file).st_size
        if file_size > 10 * 1000000:
            await message.reply_text(
                "The uploaded file is too large! Maximum file size is 10MB.", do_quote=True
            )
            return

        # Extract text based on file extension
        essay_text = ""
        if file_path.endswith(".txt"):
            with open(downloaded_file, "r", encoding="utf-8") as f:
                essay_text = f.read()
        elif file_path.endswith(".pdf"):
            with open(downloaded_file, "rb") as f:
                pdf_reader = PdfReader(f)
                content = [page.extract_text() for page in pdf_reader.pages]
                essay_text = "\n".join(content)
        elif file_path.endswith(".docx"):
            with open(downloaded_file, "rb") as f:
                document = Document(f)
                content = [paragraph.text for paragraph in document.paragraphs]
                essay_text = "\n".join(content)

        # Validate word count
        word_count = len(essay_text.split())
        if word_count < 500 or word_count > 800:
            text = (
                f"Your essay is {word_count} words. "
                "Please aim for a word count between 500 and 800 words."
            )
            await message.reply_text(text, do_quote=True)
            return

        # Successful extraction, store file ID and return essay text
        conv_data["essay_file_id"] = message.document.file_id
        return essay_text

    except Exception as exc:
        logger.error("Error extracting essay text: %s", exc)
        await message.reply_text(
            "An error occurred while processing your essay. Please try again.", do_quote=True
        )
        return

    finally:
        # Remove downloaded file (if download was successful)
        if os.path.exists(downloaded_file):
            os.remove(downloaded_file)


@upload_document
async def download_essay_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> Optional[str]:
    """Sends the user's uploaded essay file back to them."""
    query = update.callback_query
    chat = update.effective_chat
    conv_data = context.user_data["settings_data"]
    essay_file_id = conv_data["essay_file_id"]

    await query.answer()
    await query.edit_message_reply_markup(None)

    # If no file ID was found, there might be an error
    if not essay_file_id:
        logger.error("Essay file ID not found in conversation data.")
        await context.bot.send_message(chat.id, "An error occurred. Please try again later.")
        return

    try:
        await context.bot.send_message(chat.id, "Here is your essay file:")
        await context.bot.send_document(chat.id, essay_file_id)
    except Exception as exc:
        logger.error("Error sending essay text: %s", exc)
        await context.bot.send_message(
            chat.id, "An error occurred while processing your essay. Please try again."
        )
        return
