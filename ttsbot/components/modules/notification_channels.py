from typing import Dict, Optional, Union

from telegram import InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden
from telegram.ext import ContextTypes

from components.core.functions.database import get_tutor
from components.utils.constants import ERROR_CHANNEL_CHAT_ID


async def notify_via_telegram(
    user_id: int,
    notification: Dict[str, Union[str, InlineKeyboardMarkup]],
    reason: str,
    context: ContextTypes.DEFAULT_TYPE,
    pin: Optional[bool] = False,
) -> None:
    """Notifies a user via Telegram with the given notification."""
    user = await get_tutor(user_id)

    try:
        if not notification.get("photo_file_id"):
            sent_message = await context.bot.send_message(
                chat_id=user_id,
                text=notification["text"].format(user=user["first_name"]),
                parse_mode=ParseMode.HTML,
                reply_markup=notification["reply_markup"],
            )
        else:
            sent_message = await context.bot.send_photo(
                chat_id=user_id,
                photo=notification["photo_file_id"],
                caption=notification["text"].format(user=user["first_name"]),
                reply_markup=notification["reply_markup"],
                parse_mode=ParseMode.HTML,
            )

        if pin:
            await sent_message.pin()
    except BadRequest as exc:
        user = await context.bot.get_chat(user_id)
        error_message = (
            f"<b>Encountered an issue while sending notification to {user.mention_html()}</b> "
            f"(ID: {user.id})\nReason: {reason}\n\nError details:\n{exc}"
        )
        await context.bot.send_message(
            ERROR_CHANNEL_CHAT_ID, text=error_message, parse_mode=ParseMode.HTML
        )
        return
    except Forbidden as exc:
        if "user is deactivated" not in exc.message.lower():
            raise exc


async def notify_via_sms(
    phone: str,
    notification: Dict[str, Union[str, InlineKeyboardMarkup]],
) -> None:
    """Notifies a user via SMS with the given notification."""
    pass  # Not implemented yet
