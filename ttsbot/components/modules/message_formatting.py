from typing import Dict, Literal, Union

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message


def create_job_post_notification(
    post: Message,
    notification_type: Literal["telegram", "sms"],
) -> Dict[str, Union[str, InlineKeyboardMarkup]]:
    """Generates a notification message tailored for a specific delivery channel."""
    post_url = f"https://t.me/{post.chat.username}/{post.id}"

    if notification_type == "telegram":
        footer = (
            "<b>If the location is suitable for you or if the job aligns with"
            "your interests, click the button below to apply.\n\n#JobNotification</b>"
        )
        sep = "_" * 60
        post_text = post.text_html + "\n\n" + sep + "\n" + footer
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton("🔗 Apply", url=post_url),
        )

        return {
            "text": post_text,
            "reply_markup": reply_markup,
        }

    elif notification_type == "sms":
        footer = (
            "If the location is suitable for you or if the job aligns "
            "with your interests, click the link below to apply.\n\n"
            f"{post_url}"
        )
        post_text = post.text + "\n\n" + footer

        return {"text": post_text}
