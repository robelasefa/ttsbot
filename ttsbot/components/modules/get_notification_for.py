from typing import Literal, Union, Dict

from telegram import InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes

from components.utils.constants import TUTORS_GROUP_CHAT_ID


async def get_notification_for(
    post: str,
    for_: Literal["telegram", "sms"],
    context: ContextTypes.DEFAULT_TYPE,
) -> Dict[str, Union[str, InlineKeyboardMarkup]]:
    """
    Generate a notification message for a job posting, tailored for either Telegram or SMS delivery.
    """
    tutors_group_chat = await context.bot.get_chat(TUTORS_GROUP_CHAT_ID)
    
    if for_ == "telegram":
        footer = (
            "If the location is suitable for you or if the job aligns "
            "with your interests, click the button below to apply."
        )
        post = post + "\n\n" + footer
        reply_markup = InlineKeyboardMarkup.from_button(
                InlineKeyboardButton("🔗 Apply", url=tutors_group_chat.link),
            )

        return {
            "job_post_str": post,
            "reply_markup": reply_markup,
        }

    if for_ == "sms":
        footer = (
            "If the location is near for you or simply the "
            "job gets you well, click the link below to apply."
            f"\n\n{tutors_group_chat.link}"
        )
        post = post + "\n\n" + footer

        return {
           "job_post_str": post,
        }