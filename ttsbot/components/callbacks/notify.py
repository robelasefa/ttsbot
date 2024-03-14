from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import BadRequest, Forbidden

from components.core.functions.dbfunctions import get_all_tutors
from components.modules.get_notification_for import get_notification_for
from components.utils.constants import JOB_POST_START, COORDINATOR_CHAT_IDS


async def notifiy_via_telegram(
    user_id: int,
    notification: str,
    reason: str,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Notifies a user via Telegram with the given notification."""
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=notification,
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
    notification: str,
) -> None:
    """Notifies a user via SMS with the given notification."""
    pass  # Not implemented yet
    
async def notify_job_post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Notifies job posts to relevant tutors."""
    job_post = update.channel_post
    posted_by = job_post.from_user
    post = job_post.text

    if posted_by.id not in COORDINATOR_CHAT_IDS or not post.startswith(JOB_POST_START):
        return
    
    if (tutors := (await get_all_tutors())):
        for tutor in tutors:
            if tutor["notification_preferences"]["telegram"]:
                notification = await get_notification_for(post, "telegram")
                await notifiy_via_telegram(tutor["tutor_id"], notification, "job post", context)
                
            if tutor["notification_preferences"]["sms"]:
                notification = await get_notification_for(post, "sms")
                await notify_via_sms(tutor["phone"][0], notification)