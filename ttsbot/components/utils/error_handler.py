import html
import json
import logging
import traceback

from telegram import Update
from telegram.constants import MessageLimit, ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

from components.utils.constants import ERROR_CHANNEL_CHAT_ID
from components.utils.util import get_dtm_str

logger = logging.getLogger(__name__)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Logs the error, formats a detailed message, and sends a notification
    to the developer's Telegram channel for debugging purposes.
    """
    # Log the error
    logger.error("Exception while handling an update:", exc_info=context.error)

    # Format the exception
    tb_list = traceback.format_exception(None, context.error, context.error.__traceback__)
    tb_string = "".join(tb_list)
    update_str = update.to_dict() if isinstance(update, Update) else str(update)
    error_message_1 = (
        f"<b>{get_dtm_str()}</b>\n\n"
        "<strong>An Exception was raised while handling an update</strong>\n\n"
        f"<pre>update = {html.escape(json.dumps(update_str, indent=2, ensure_ascii=False))}</pre>"
    )
    error_message_2 = f"<pre>{html.escape(tb_string)}</pre>"

    # Send the messages
    try:
        # Send the update and the traceback in two parts to reduce the chance of hitting max length
        sent_message = await context.bot.send_message(
            chat_id=ERROR_CHANNEL_CHAT_ID, text=error_message_1, parse_mode=ParseMode.HTML
        )
        await sent_message.reply_html(error_message_2, do_quote=True)

    except BadRequest as exc:
        if "too long" in exc.message.lower():
            max_length = round(MessageLimit.MAX_TEXT_LENGTH, -3)
            num_chunks = (len(tb_string) // max_length) + 1
            error_chunks = [
                tb_string[i : i + max_length] for i in range(0, len(tb_string), max_length)
            ]

            error_message = (
                f"<b>{get_dtm_str()}</b>\n\n"
                "<strong>The Traceback is too long to send in a single message. "
                f"Splitting into {num_chunks} chunks.\n\nCode snippet that "
                f"caused the error:</strong>\n<code>{html.escape(str(context.error))}</code>"
            )
            sent_message = await context.bot.send_message(
                chat_id=ERROR_CHANNEL_CHAT_ID, text=error_message, parse_mode=ParseMode.HTML
            )
            for i, chunk in enumerate(error_chunks):
                await sent_message.reply_html(
                    text=f"<strong>Chunk {i+1}/{num_chunks}:</strong>\n\n<code>{chunk}</code>",
                    do_quote=True,
                )
        else:
            raise exc
