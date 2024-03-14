from telegram import Update
from telegram.ext import ContextTypes


async def help(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    
    help_msg = (
        "HELP"
    )
    await message.reply_text(help_msg)