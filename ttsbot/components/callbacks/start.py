from telegram import Update
from telegram.ext import ContextTypes


async def start(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    
    start_msg = (
        "START"
    )
    await message.reply_text(start_msg)