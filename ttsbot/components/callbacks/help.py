from telegram import LinkPreviewOptions, Update
from telegram.ext import ContextTypes

from components.utils.constants import SUPPORT_GROUP_USERNAME


async def help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a message listing available bot commands and their descriptions to users."""
    message = update.message

    commands_section = "\n".join(
        f"• /{command}: {description}"
        for command, description in [
            ("start", "Start the bot."),
            ("register", "Register with the bot."),
            ("profile", "View your profile information."),
            ("settings", "Configure your settings and preferences."),
            ("help", "Get assistance on using bot features."),
        ]
    )

    help_message = (
        f"<b>{context.bot.first_name} Help</b>\n\n"
        "Here are some commands you can use:\n"
        f"{commands_section}\n\n"
        "🔍 Need more help or have questions? Join our vibrant "
        f'<b><a href="https://t.me/{SUPPORT_GROUP_USERNAME}">support group</a></b> '
        "for personalized assistance and tips! 🌟💬"
    )
    await message.reply_html(
        text=help_message,
        link_preview_options=LinkPreviewOptions(is_disabled=True),
    )
