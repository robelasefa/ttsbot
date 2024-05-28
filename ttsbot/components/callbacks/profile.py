from telegram import Update
from telegram.ext import ContextTypes

from components.core.functions.decorators import registration_required
from components.utils.util import format_tutor_data, get_editable_fields, load_tutor


@registration_required
async def profile(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Presents a tutor's profile information upon receiving the '/profile' command."""
    message = update.message
    user = update.effective_user
    tutor = await load_tutor(user.id)

    # Filter editable fields from loaded tutor data
    editable_fields = get_editable_fields()
    profile_data = {key: tutor[key] for key in editable_fields if key in tutor}

    profile_message = format_tutor_data(profile_data)
    await message.reply_html(f"<b>Your Profile</b>\n\n{profile_message}")
