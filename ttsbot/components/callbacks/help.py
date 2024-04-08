from telegram import Update, LinkPreviewOptions
from telegram.ext import ContextTypes

from components.utils.constants import SUPPORT_GROUP_USERNAME


async def help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    
    help_message = (
        f"<b>{context.bot.first_name} Help</b>\n\n"
        "Here are some commands you can use:\n"
        "- /start: Start the bot.\n"
        "- /register: Register with the bot.\n"
        "- /settings: Configure your settings and preferences.\n"
        "- /help: Get assistance on using bot features.\n\n"
        "🔍 Need more help or have questions? Join our vibrant "
        f'<b><a href="https://t.me/{SUPPORT_GROUP_USERNAME}">support group</a></b> '
        "for personalized assistance and tips! 🌟💬"
    )
    await message.reply_html(
        text=help_message,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )