from telegram import Update, LinkPreviewOptions
from telegram.ext import ContextTypes

from components.utils.constants import JOB_POST_CHANNEL_CHAT_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    
    job_post_channel_chat = await context.bot.get_chat(JOB_POST_CHANNEL_CHAT_ID)
    start_msg = (
        f"🤖 <b>Welcome to {context.bot.first_name} - Your Personal "
        f'<a href="{job_post_channel_chat.link}">tts</a> Assistant!</b> ✨\n\n'
        "🎓 TTS (Temaribet Tutoring Service) is here to help connect you with exciting "
        "job opportunities to share your expertise with students of all grade levels!\n\n"
        "🔔 Get instant notifications for new job postings and stay updated on the latest "
        "tutoring opportunities right here on Telegram and through SMS alerts. 📱💬\n\n"
        f"👩‍🏫👨‍🏫 To explore all the capabilities of bot and stay connected, "
        "simply use the /register command to get started.\n\n"
        "🚀 Let's work together to empower students and shape the future of education! 💪📚"
    )
    await message.reply_html(start_msg, link_preview_options=LinkPreviewOptions(is_disabled=True))