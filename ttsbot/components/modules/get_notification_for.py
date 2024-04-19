from typing import Literal, Union, Dict

from telegram import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)


def get_notification_for(
    post: Message,
    for_: Literal["telegram", "sms"],
) -> Dict[str, Union[str, InlineKeyboardMarkup]]:
    """
    Generate a notification message for a job posting, tailored for either Telegram or SMS delivery.
    """
    post_url = f"https://t.me/{post.chat.username}/{post.id}"
    
    if for_ == "telegram":
        footer = (
            "<b>If the location is suitable for you or if the job aligns "
            "with your interests, click the button below to apply.</b>"
        )
        post_text = post.text_html + "\n\n" + "_" * 60 + "\n" + footer
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton("🔗 Apply", url=post_url),
        )

        return {
            "text": post_text,
            "reply_markup": reply_markup,
        }
        
    elif for_ == "sms":
        footer = (
            "If the location is suitable for you or if the job aligns "
            "with your interests, click the link below to apply.\n\n"
            f"{post_url}"
        )
        post_text = post.text + "\n\n" + footer

        return {
           "text": post_text,
        }