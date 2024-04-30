import asyncio
import re
from typing import Dict, Optional, Union

from telegram import Update, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import ContextTypes
from telegram.error import BadRequest, Forbidden

from components.core.functions.database import get_all_tutors, get_tutor
from components.modules.get_notification_for import get_notification_for
from components.utils.constants import JOB_POST_PATTERN


async def notifiy_via_telegram(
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
        error_message = (
            f"Unable to reach user[{user_id}] with {reason} notification.\n\n"
            f"Error:\n{exc}"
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

    if not re.search(JOB_POST_PATTERN, job_post.text, re.IGNORECASE):
        return
    
    if (tutors := (await get_all_tutors())):
        notification = get_notification_for(job_post, "telegram")
        
        context.application.create_task(
            asyncio.gather(
                *(
                    notifiy_via_telegram(
                        tutor["tutor_id"], notification, "job post", context
                    ) for tutor in tutors if tutor["notification_preferences"]["telegram"]
                )
            )
        )
        for tutor in tutors:
            if tutor["notification_preferences"]["sms"]:
                notification = get_notification_for(job_post, "sms")
                await notify_via_sms(tutor["phone"][0], notification)