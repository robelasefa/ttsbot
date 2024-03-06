from typing import Literal, Dict

from telegram import InlineKeyboardMarkup, InlineKeyboardButton 


def get_notification_for(
    post: str,
    for_: Literal["telegram", "sms"]
) -> Dict:
    tutors_group_link = ""
    if for_ == "telegram":
        footer = (
            "If the location is near for you or simply the "
            "job gets you well, click the button below to apply."
        )
        post = post + "\n\n" + footer
        reply_markup = InlineKeyboardMarkup.from_button(
                InlineKeyboardButton("Apply", url=tutors_group_link),
            )

        return {
            "job_post_str": post,
            "reply_markup": reply_markup,
        }

    if for_ == "sms":
        footer = (
            "If the location is near for you or simply the "
            "job gets you well, click the link below to apply."
            f"\n\n{tutors_group_link}"
        )
        post = post + "\n\n" + footer

        return {
           "job_post_str": post,
        }