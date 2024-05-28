import logging
import os
import sys
from typing import cast

from mongopersistence import MongoPersistence
from telegram import Bot, BotCommandScopeAllPrivateChats, BotCommandScopeChat, Update
from telegram.constants import ParseMode
from telegram.ext import (
    AIORateLimiter,
    Application,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    InvalidCallbackData,
    MessageHandler,
    TypeHandler,
    filters,
)

from components.callbacks.admin import admin_handlers
from components.callbacks.help import help
from components.callbacks.notify import notify_job_post
from components.callbacks.profile import profile
from components.callbacks.register import registeration_conv_handler
from components.callbacks.settings import settings_conv_handler
from components.callbacks.start import start
from components.utils.constants import (
    ADMIN_USER_CHAT_IDS,
    ERROR_CHANNEL_CHAT_ID,
    JOB_POST_CHANNEL_CHAT_ID,
)
from components.utils.error_handler import error_handler
from components.utils.util import (
    build_command_list,
    delete_message_onclick,
    get_dtm_str,
    handle_invalid_button,
    top_handler,
)
from config import (
    BOT_API_TOKEN,
    DEV_BOT_API_TOKEN,
    DEV_MODE,
    MONGODB_CONN_STRING,
    MONGODB_DATABASE,
)

# Enable logging
if not DEV_MODE:
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d, %I:%M%p",
    )
else:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d, %I:%M%p",
    )
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


async def post_init(app: Application) -> None:
    """Initializes app and sets bot commands."""
    bot = cast(Bot, app.bot)

    if not DEV_MODE:
        await bot.send_message(
            chat_id=ERROR_CHANNEL_CHAT_ID,
            text=f"<strong>{get_dtm_str()}\n\nStarting...</strong>",
            parse_mode=ParseMode.HTML,
        )

    # Set commands
    await bot.set_my_commands(
        build_command_list(private=True),
        scope=BotCommandScopeAllPrivateChats(),
    )

    for admin_id in ADMIN_USER_CHAT_IDS:
        await bot.set_my_commands(
            build_command_list(private=True, admins=True),
            scope=BotCommandScopeChat(admin_id),
        )


async def post_stop(app: Application) -> None:
    """Sends shutdown message if not in dev mode."""
    bot = cast(Bot, app.bot)

    if not DEV_MODE:
        await bot.send_message(
            chat_id=ERROR_CHANNEL_CHAT_ID,
            text=f"<strong>{get_dtm_str()}\n\nShutting down...</strong>",
            parse_mode=ParseMode.HTML,
        )


def main():
    """Sets up and runs the main application."""
    # Set Telegram API token
    token = BOT_API_TOKEN if not DEV_MODE else DEV_BOT_API_TOKEN

    # Connect to MongoDB persistence
    mongopersistence = MongoPersistence(
        mongo_url=MONGODB_CONN_STRING,
        db_name=MONGODB_DATABASE,
        name_col_user_data="user_data",
        name_col_chat_data="chat_data",
        name_col_bot_data="bot_data",
        create_col_if_not_exist=True,
        ignore_general_data=["cache"],
        load_on_flush=False,
    )

    # Build bot application
    app = (
        ApplicationBuilder()
        .token(token)
        .post_init(post_init)
        .post_stop(post_stop)
        .arbitrary_callback_data(True)
        .persistence(mongopersistence)
        .rate_limiter(AIORateLimiter(max_retries=10))
        .build()
    )

    # Initialize app data
    app.bot_data["restart"] = False

    # Priority update handler
    app.add_handler(TypeHandler(Update, top_handler), group=-2)

    # Admin handlers
    app.add_handlers(admin_handlers)

    # Command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("profile", profile))
    app.add_handler(CommandHandler("help", help))

    # Message handler for job post notifications
    app.add_handler(
        MessageHandler(
            filters.Chat(JOB_POST_CHANNEL_CHAT_ID)
            & filters.UpdateType.CHANNEL_POST
            & ~filters.IS_AUTOMATIC_FORWARD,
            notify_job_post,
            block=False,
        )
    )

    # Callback query handlers for specific patterns
    app.add_handler(CallbackQueryHandler(handle_invalid_button, pattern=InvalidCallbackData))
    app.add_handler(CallbackQueryHandler(delete_message_onclick, pattern="^DELETE_ONCLICK$"))

    # Conversation handlers
    app.add_handler(registeration_conv_handler)
    app.add_handler(settings_conv_handler)

    # Error handler
    app.add_error_handler(error_handler)

    # Start polling for updates
    app.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)

    # Handle application restart if needed
    if app.bot_data["restart"]:
        os.execl(sys.executable, sys.executable, *sys.argv)


# Main entry point for script execution
if __name__ == "__main__":
    main()
