import asyncio
import logging
import re

from telegram import Update
from telegram.ext import ContextTypes

from components.core.functions.database import get_all_tutors, update_tutor_field
from components.modules.message_formatting import create_job_post_notification
from components.modules.notification_channels import notify_via_sms, notify_via_telegram
from components.utils.constants import JOB_POST_PATTERN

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
                        tutor["tutor_id"], telegram_notification, "job post", context
                    ),
                    update_tutor_field(
                        tutor["tutor_id"], "job_notifications_sent.telegram", 1, "$inc"
                    ),
                )
                for tutor in tutors
                if tutor["notification_preferences"]["telegram"]
            )
        )
    )

    # Log total notified for Telegram after the loop completes
    telegram_notified_count = sum(
        tutor["notification_preferences"]["telegram"] for tutor in tutors
    )
    logger.info("Sent Telegram notification for job post to %d tutors.", telegram_notified_count)

    for tutor in tutors:
        if tutor["notification_preferences"]["sms"]:
            await notify_via_sms(tutor["phone_numbers"][0], sms_notification)
            await update_tutor_field(tutor["tutor_id"], "job_notifications_sent.sms", 1, "$inc")

    # Log total notified for SMS after the loop completes
    sms_notified_count = sum(tutor["notification_preferences"]["sms"] for tutor in tutors)
    logger.info("Sent SMS notification for job post to %d tutors.", sms_notified_count)
