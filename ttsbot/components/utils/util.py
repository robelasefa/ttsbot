import datetime
from typing import Any, Dict, List, Union

from telegram import (
    Update, 
    BotCommand,
    ChatMember,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import ContextTypes, ApplicationHandlerStop

from components.utils.constants import JOB_POST_CHANNEL_CHAT_ID, ADMIN_USER_CHAT_IDS


def truncate_str(string: str, max_length: int) -> str:
    return (string[:max_length] + "...") if len(string) > max_length else string

def get_dtm_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d, %I:%M%p")
    
async def raise_app_handler_stop(_: Update, __: ContextTypes.DEFAULT_TYPE) -> None:
    raise ApplicationHandlerStop

def build_commad_list(
    private: bool = False,
) -> List[BotCommand]:
    """Generate a list of `BotCommand` objects representing the available commands for the bot."""
    base_commands = [
        BotCommand("start", "Start"),
        BotCommand("register", "Register"),
        BotCommand("settings", "Settings"),
        BotCommand("help", "Help"),
    ]
    if private:
        return base_commands
    
async def members_only(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Restrict bot functionality to members of the job posting channel,
    prompting non-members to join before proceeding.
    """
    if chat := update.effective_chat:
        if not chat.type == chat.PRIVATE:
            return
        
    user = update.effective_user
    if user.id in ADMIN_USER_CHAT_IDS:
        return
    
    member = await context.bot.get_chat_member(
        chat_id=JOB_POST_CHANNEL_CHAT_ID,
        user_id=user.id,
    )

    if not member.status in [
        ChatMember.ADMINISTRATOR,
        ChatMember.OWNER,
        ChatMember.MEMBER,
    ]:
        invite_link = await context.bot.create_chat_invite_link(
            chat_id=JOB_POST_CHANNEL_CHAT_ID,
            name="bot-initiated-channel-subscription-link",
        )
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton("Join Our Channnel", url=invite_link)
        )
        await update.message.reply_text(
            "Please subscribe to the channel "
            "to use the bot, and try again.",
            reply_markup=reply_markup,
        )
        await raise_app_handler_stop(update, context)

def can_edit_profile(settings_data: Dict[str, Any]) -> Union[bool, int]:
    """Check if a tutor can edit their profile based on the last edit timestamp."""
    last_edit_timestamp = settings_data.get("profile_last_edit_timestamp")
    if not last_edit_timestamp:
        return True
    
    last_edit_date = datetime.datetime.strptime(
        last_edit_timestamp, "%Y-%m-%d, %I:%M%p"
    )
    current_date = datetime.datetime.now()
    days_since_last_edit = (current_date - last_edit_date).days

    if days_since_last_edit >= 15:
        return True
    else:
        days_remaining = 15 - days_since_last_edit
        return days_remaining