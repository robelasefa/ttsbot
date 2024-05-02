import asyncio
import re

from telegram import Update
from telegram.ext import ContextTypes

from components.core.functions.database import get_all_tutors
from components.modules.get_notification_for import get_notification_for
from components.modules.notification_channels import notify_via_sms, notify_via_telegram
from components.utils.constants import JOB_POST_PATTERN


async def notify_job_post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Notifies job posts to relevant tutors."""
    job_post = update.channel_post

    if not job_post.text or not re.search(
        JOB_POST_PATTERN, job_post.text, re.IGNORECASE
    ):
        return

    if (tutors := (await get_all_tutors())):
        notification = get_notification_for(job_post, "telegram")

        context.application.create_task(
            asyncio.gather(
                *(
                    notify_via_telegram(
                        tutor["tutor_id"], notification, "job post", context
                    ) for tutor in tutors if tutor["notification_preferences"]["telegram"]
                )
            )
        )
        for tutor in tutors:
            if tutor["notification_preferences"]["sms"]:
                notification = get_notification_for(job_post, "sms")
                await notify_via_sms(tutor["phone"][0], notification)
