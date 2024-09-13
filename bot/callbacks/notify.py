import asyncio
import logging
import re

from telegram import Update
from telegram.ext import ContextTypes

from utils.constants import JOB_POST_PATTERN
from utils.database import get_all_tutors, update_tutor_field
from utils.notifications import create_job_post_notification, notify_via_sms, notify_via_telegram

logger = logging.getLogger(__name__)


async def notify_job_post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Notifies job posts to relevant tutors."""
    job_post = update.channel_post

    # Validate job post
    if not job_post.text or not re.search(JOB_POST_PATTERN, job_post.text, re.IGNORECASE):
        logger.debug("Ignoring update - job post pattern not found")
        return

    # Fetch tutors and create notification
    tutors = await get_all_tutors()
    if not tutors:
        logger.info("No tutors found to notify about job post.")
        return

    telegram_notification = create_job_post_notification(job_post, "telegram")
    sms_notification = create_job_post_notification(job_post, "sms")

    # Asynchronous tasks for Telegram notifications to avoid flood limits
    context.application.create_task(
        asyncio.gather(
            *(
                asyncio.gather(
                    notify_via_telegram(
                        tutor["tutorId"], telegram_notification, "job post", context
                    ),
                    update_tutor_field(
                        tutor["tutorId"], "jobNotificationsSent.telegram", 1, "$inc"
                    ),
                )
                for tutor in tutors
                if tutor["notificationPreferences"]["telegram"]
            )
        )
    )

    # Log total notified for Telegram after the loop completes
    telegram_notified_count = sum(
        tutor["notificationPreferences"]["telegram"] for tutor in tutors
    )
    logger.info("Sent Telegram notification for job post to %d tutors.", telegram_notified_count)

    for tutor in tutors:
        if tutor["notificationPreferences"]["sms"]:
            await notify_via_sms(tutor["phones"][0], sms_notification)
            await update_tutor_field(tutor["tutorId"], "jobNotificationsSent.sms", 1, "$inc")

    # Log total notified for SMS after the loop completes
    sms_notified_count = sum(tutor["notificationPreferences"]["sms"] for tutor in tutors)
    logger.info("Sent SMS notification for job post to %d tutors.", sms_notified_count)
