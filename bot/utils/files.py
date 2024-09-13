import logging
import os
from typing import Optional

from docx import Document
from pypdf import PdfReader
from telegram import Update
from telegram.ext import ContextTypes

from utils.decorators import typing, upload_document

logger = logging.getLogger(__name__)

ALLOWED_FILE_FORMATS = (".txt", ".pdf", ".docx")


@typing
async def extract_essay_text(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> Optional[str]:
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
        _, ext = os.path.splitext(file_path)
        if ext not in ALLOWED_FILE_FORMATS:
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

    except Exception as exc:  # pylint: disable=broad-exception-caught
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

    # If no file ID was found, there might be an error
    if not essay_file_id:
        logger.error("Essay file ID not found in conversation data.")
        await context.bot.send_message(chat.id, "An error occurred. Please try again later.")
        return

    try:
        await context.bot.send_message(chat.id, "Here is your essay file:")
        await context.bot.send_document(chat.id, essay_file_id)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        logger.error("Error sending essay text: %s", exc)
        await context.bot.send_message(
            chat.id, "An error occurred while processing your essay. Please try again."
        )
        return
