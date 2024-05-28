from telegram import LinkPreviewOptions, Update
from telegram.ext import ContextTypes

from components.utils.constants import JOB_POST_CHANNEL_USERNAME


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a welcome message to users."""
    message = update.message

    start_message = (
        f"🤖 <b>Welcome to {context.bot.first_name} - Your Personal "
        f'<a href="https://t.me/{JOB_POST_CHANNEL_USERNAME}">tts</a> Assistant!</b> ✨\n\n'
        "🎓 TTS (Temaribet Tutoring Services) is here to help connect you with students & job "
        "opportunities.\n\n"
        "🔔 Get instant notifications for new job postings and stay updated on the latest "
        "tutoring opportunities right here on Telegram and through SMS alerts. 📱💬\n\n"
        f"👩‍🏫👨‍🏫 Ready to join? Use /register to get started."
    )
    await message.reply_html(
        text=start_message,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
