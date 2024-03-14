import re
from typing import Dict, Union

from telegram import Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from telegram.error import BadRequest, Forbidden

from components.core.functions.dbfunctions import get_all_tutors
from components.modules.get_notification_for import get_notification_for
from components.utils.constants import JOB_POST_START, TUTORS_GROUP_CHAT_ID


async def notifiy_via_telegram(
    user_id: int,
    notification: Dict[str, Union[str, InlineKeyboardMarkup]],
    reason: str,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Notifies a user via Telegram with the given notification."""
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=notification["job_post_str"],
            reply_markup=notification["reply_markup"],
        )
    except BadRequest as exc:
        error_message = (
            f"Unable to reach user[{user_id}] with {reason} notification.\n\n"
            f"Here is why: \n{exc}"
        )
        raise BadRequest(error_message) from exc
    except Forbidden as exc:
        if "user is deactivated" not in exc.message.lower():
            raise exc

async def notify_via_sms(
    phone: str,
    notification: Dict[str, Union[str, InlineKeyboardMarkup]],
) -> None:
    """Notifies a user via SMS with the given notification."""
    pass  # Not implemented yet
    
async def notify_job_post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Notifies job posts to relevant tutors."""
    job_post = update.channel_post
    post = job_post.text

    if not re.match(JOB_POST_START, post):
        return
    
    tutors_group_chat = await context.bot.get_chat(TUTORS_GROUP_CHAT_ID)
    if (tutors := (await get_all_tutors())):
        for tutor in tutors:
            if tutor["notification_preferences"]["telegram"]:
                notification = get_notification_for(post, "telegram", tutors_group_chat.invite_link)
                await notifiy_via_telegram(tutor["tutor_id"], notification, "job post", context)
                
            if tutor["notification_preferences"]["sms"]:
                notification = await get_notification_for(post, "sms")
                await notify_via_sms(tutor["phone"][0], notification)