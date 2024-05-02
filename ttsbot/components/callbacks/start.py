from telegram import Update, LinkPreviewOptions
from telegram.ext import ContextTypes

from components.utils.constants import JOB_POST_CHANNEL_USERNAME


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    
    start_message = (
        f"🤖 <b>Welcome to {context.bot.first_name} - Your Personal "
        f'<a href="https://t.me/{JOB_POST_CHANNEL_USERNAME}">tts</a> Assistant!</b> ✨\n\n'
        "🎓 TTS (Temaribet Tutoring Service) is here to help connect you with exciting "
        "job opportunities to share your expertise with students of all grade levels!\n\n"
        "🔔 Get instant notifications for new job postings and stay updated on the latest "
        "tutoring opportunities right here on Telegram and through SMS alerts. 📱💬\n\n"
        f"👩‍🏫👨‍🏫 To explore all the capabilities of bot and stay connected, "
        "simply use the /register command to get started.\n\n"
        "🚀 Let's work together to empower students and shape the future of education! 💪📚"
    )
    """
    **Hi there! **

    Temaribet Tutoring Services (TTS) connects you with students & job opportunities.

    Get notified instantly: New postings & alerts on Telegram & SMS.

    Ready to join? Use /register to get started.
    """
    await message.reply_html(
        text=start_message,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )