import datetime
from typing import List, Pattern

from telegram import (
    Update,
    BotCommand,
    ChatMember,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import ContextTypes, ApplicationHandlerStop

from components.utils.constants import (
    ADMIN_USER_CHAT_IDS,
    ERROR_CHANNEL_CHAT_ID,
    FIELD_VALIDATORS,
    JOB_POST_CHANNEL_CHAT_ID,
    JOB_POST_CHANNEL_USERNAME,
)


def truncate_str(string: str, max_length: int) -> str:
    return (string[:max_length] + "...") if len(string) > max_length else string

def get_dtm_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d, %I:%M%p")
    
async def raise_app_handler_stop(_: Update, __: ContextTypes.DEFAULT_TYPE) -> None:
    raise ApplicationHandlerStop

def build_command_list(
    private: bool = False,
    admins: bool = False,
) -> List[BotCommand]:
    """Generate a list of `BotCommand` objects representing the available commands for the bot."""
    base_commands = [
        BotCommand("start", "✨ Start"),
        BotCommand("register", "👨‍🏫 Register"),
        BotCommand("settings", "⚙ Settings"),
        BotCommand("help", "❓ Help"),
    ]
    admin_command = [BotCommand("admin", "👨‍💻 Admin")]
    
    if private and admins:
        return base_commands + admin_command
    elif private:
        return base_commands
    
async def top_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Perform preliminary checks before processing any update received from Telegram server.
    It acts as the initial gatekeeper for incoming updates validating them before any other
    handlers registered in the bot are invoked.
    """
    # Don't handle messages that were sent in the error channel
    if (chat := update.effective_chat):
        if chat.id == ERROR_CHANNEL_CHAT_ID:
            await raise_app_handler_stop(update, context)
    
    # Restrict bot functionality to members of the job posting channel,
    # prompting non-members to join before proceeding.
    if (chat := update.effective_chat):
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
        reply_markup = InlineKeyboardMarkup.from_button(
            InlineKeyboardButton("📢 Join Our Channnel 📢", url=f"https://t.me/{JOB_POST_CHANNEL_USERNAME}")
        )
        await update.message.reply_text(
            "To use the bot, please subscribe to our channel first and give it another try.",
            reply_markup=reply_markup,
        )
        
        await raise_app_handler_stop(update, context)
    
def get_validator_pattern(field: str) -> Pattern:
    """Retrieve the regex pattern associated with the `field`, resolving any aliases if present."""
    FIELD_ALIASES = {
        "phone_1": "phone",
        "phone_2": "phone",
        "emergency_contact_information": "emergency_contact_info",
    }
    
    if field in FIELD_VALIDATORS:
        return FIELD_VALIDATORS[field]
    
    try:
        if field in FIELD_ALIASES:
            resolved_field = FIELD_ALIASES[field]
            
        if resolved_field in FIELD_VALIDATORS:
            return FIELD_VALIDATORS[resolved_field] 
    except UnboundLocalError:
        return ".*"
    
def format_field_name(field: str) -> str:
    """Format a field name for display."""
    lowercase_words = {"of"}
    uppercase_words = {"cgpa", "sms"}
        
    return " ".join(
        word.upper() if word in uppercase_words else (word.lower() if word in lowercase_words else word.title())
        for word in field.replace("_", " ").split()
    )

async def handle_invalid_button(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Inform the user that the button is no longer available."""
    query = update.callback_query

    await query.answer("⚠ Couldn't process this button click", show_alert=True)

async def unpin_message_onclick(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Unpin pinned message containing inline button when the button is clicked."""
    query = update.callback_query
    
    await query.answer()
    await query.unpin_message()
