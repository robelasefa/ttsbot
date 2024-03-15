from typing import Literal, Union, Dict

from telegram import InlineKeyboardMarkup, InlineKeyboardButton

from components.utils.constants import TUTORS_GROUP_USERNAME

def get_notification_for(
    post: str,
    for_: Literal["telegram", "sms"],
) -> Dict[str, Union[str, InlineKeyboardMarkup]]:
    """
    Generate a notification message for a job posting, tailored for either Telegram or SMS delivery.
    """
    if for_ == "telegram":
        footer = (
            "If the location is suitable for you or if the job aligns "
            "with your interests, click the button below to apply."
        )
        post = post + "\n\n" + footer
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton("🔗 Apply", url=f"https://t.me/{TUTORS_GROUP_USERNAME}"),
        )

        return {
            "job_post_str": post,
            "reply_markup": reply_markup,
        }

    if for_ == "sms":
        footer = (
            "If the location is near for you or simply the "
            "job gets you well, click the link below to apply.\n\n"
            f"https://t.me/{TUTORS_GROUP_USERNAME}"
        )
        post = post + "\n\n" + footer

        return {
           "job_post_str": post,
        }