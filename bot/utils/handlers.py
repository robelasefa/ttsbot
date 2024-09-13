from typing import cast

from callbacks.stats import BotStats
from config import DEBUG
from ptbstats import register_stats, set_application
from telegram import (
    Bot,
    BotCommandScopeAllPrivateChats,
    BotCommandScopeChat,
    ChatMember,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import (
    Application,
    ApplicationHandlerStop,
    ContextTypes,
    InvalidCallbackData,
    filters,
)
from utils.commands import build_command_list
from utils.constants import (
    ADMIN_CHAT_IDS,
    ERROR_CHANNEL_CHAT_ID,
    JOB_POST_CHANNEL_CHAT_ID,
    JOB_POST_CHANNEL_USERNAME,
)
from utils.shortcuts import get_dtm_str


async def post_init(application: Application) -> None:
    """Initializes the application and sets bot commands."""
    bot = cast(Bot, application.bot)

    if not DEBUG:
        await bot.send_message(
            chat_id=ERROR_CHANNEL_CHAT_ID,
            text=f"<strong>{get_dtm_str()}\n\nStarting...</strong>",
            parse_mode=ParseMode.HTML,
        )

    # Set up stats
    set_application(application)

    # Register custom stat for counting text messages
    register_stats(
        BotStats(
            "texts",
            lambda u: bool(u.message and (filters.TEXT & ~filters.COMMAND).check_update(u)),
        ),
        admin_id=ADMIN_CHAT_IDS,
    )

    # Register custom stat for counting button clicks
    register_stats(
        BotStats("clicks", lambda u: bool(u.callback_query and u.callback_query.data)),
        admin_id=ADMIN_CHAT_IDS,
    )

    # Register custom stat for counting invalid button clicks
    register_stats(
        BotStats(
            "invalidclicks",
            lambda u: bool(u.callback_query and u.callback_query.data == InvalidCallbackData),
        ),
        admin_id=ADMIN_CHAT_IDS,
    )

    # Register bot commands for private chats
    await bot.set_my_commands(
        build_command_list(private=True),
        scope=BotCommandScopeAllPrivateChats(),
    )

    # Register additional commands for admins
    for admin_id in ADMIN_CHAT_IDS:
        await bot.set_my_commands(
            build_command_list(private=True, admins=True),
            scope=BotCommandScopeChat(admin_id),
        )


async def post_stop(application: Application) -> None:
    """Sends a shutdown message to the error channel if not in dev mode."""
    bot = cast(Bot, application.bot)

    if not DEBUG:
        await bot.send_message(
            chat_id=ERROR_CHANNEL_CHAT_ID,
            text=f"<strong>{get_dtm_str()}\n\nShutting down...</strong>",
            parse_mode=ParseMode.HTML,
        )


async def top_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Performs preliminary checks before processing any update. Acts as a gatekeeper for incoming
    updates, validating them before any other handlers registered in the bot are invoked.
    """
    # Check for updates from error channel and stop processing if needed
    if update.effective_chat and update.effective_chat.id == ERROR_CHANNEL_CHAT_ID:
        raise ApplicationHandlerStop

    # Skip checks for admins
    if update.effective_user and update.effective_user.id in ADMIN_CHAT_IDS:
        return

    # Check for private chat and bot maintenance mode
    if (
        update.message
        and update.effective_chat
        and update.effective_chat.type == update.effective_chat.PRIVATE
    ):
        # Check bot maintenance mode
        if context.bot_data.get("bot_under_maintenance", False):
            text = (
                f"<b>{context.bot.first_name}</b> is currently on a break. "
                "Give it a moment and try again later."
            )

            await update.message.reply_html(text)
            raise ApplicationHandlerStop

        # Check subscription for non-admin private chats
        try:
            member = await context.bot.get_chat_member(
                chat_id=JOB_POST_CHANNEL_CHAT_ID, user_id=update.effective_user.id
            )
            if member.status not in [
                ChatMember.ADMINISTRATOR,
                ChatMember.OWNER,
                ChatMember.MEMBER,
            ]:
                # User not subscribed, send message and terminate
                reply_markup = InlineKeyboardMarkup.from_button(
                    InlineKeyboardButton(
                        "📢 Join Our Channnel 📢", url=f"https://t.me/{JOB_POST_CHANNEL_USERNAME}"
                    )
                )
                text = (
                    "To use the bot, please subscribe to our "
                    "channel first and give it another try."
                )
                await update.message.reply_text(text, reply_markup=reply_markup)
                raise ApplicationHandlerStop
        except BadRequest as exc:
            if "User not found" not in exc.message:
                raise


async def handle_invalid_button(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Informs the user that the button is no longer available."""
    query = update.callback_query

    await query.answer("⚠ Couldn't process this button click", show_alert=True, cache_time=10)


async def delete_message_onclick(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    """Deletes message containing inline button when the button is clicked."""
    query = update.callback_query

    await query.answer()
    await query.delete_message()
