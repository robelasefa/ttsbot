from typing import Dict, Literal, Optional, Union

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden
from telegram.ext import ContextTypes

from utils.constants import ERROR_CHANNEL_CHAT_ID


def create_job_post_notification(  # pylint: disable=inconsistent-return-statements
    post: Message,
    notification_type: Literal["telegram", "sms"],
) -> Optional[Dict[str, Union[str, InlineKeyboardMarkup]]]:
    """Generates a notification message tailored for a specific delivery channel."""
    post_url = f"https://t.me/{post.chat.username}/{post.id}"
    if not post.text:
        return None

    if notification_type == "telegram":
        footer = (
            "<b>If the location is suitable for you or if the job aligns with"
            "your interests, click the button below to apply.\n\n#JobNotification</b>"
        )
        sep = "_" * 60
        post_text = post.text_html + "\n\n" + sep + "\n" + footer
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton("🔗 Apply", url=post_url),
        )

        return {"text": post_text, "reply_markup": reply_markup}

    if notification_type == "sms":
        footer = (
            "If the location is suitable for you or if the job aligns "
            "with your interests, click the link below to apply.\n\n"
            f"{post_url}"
        )
        post_text = post.text + "\n\n" + footer

        return {"text": post_text}


async def notify_via_telegram(
    user_id: int,
    notification: Dict[str, Union[str, InlineKeyboardMarkup]],
    reason: str,
    context: ContextTypes.DEFAULT_TYPE,
    pin: Optional[bool] = False,
) -> None:
    """Notifies a user via Telegram with the given notification."""
    user = await context.bot.get_chat(user_id)

    try:
        if not notification.get("document_file_id"):
            sent_message = await context.bot.send_message(
                chat_id=user_id,
                text=notification["text"].format(user=user.first_name),
                parse_mode=ParseMode.HTML,
                reply_markup=notification["reply_markup"],
            )
        else:
            sent_message = await context.bot.send_document(
                chat_id=user_id,
                document=notification["document_file_id"],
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


# Not implemented yet
async def notify_via_sms(
    phone: str,  # pylint: disable=unused-argument
    notification: Dict[str, Union[str, InlineKeyboardMarkup]],  # pylint: disable=unused-argument
) -> None:
    """Notifies a user via SMS with the given notification."""
    pass  # pylint: disable=unnecessary-pass
