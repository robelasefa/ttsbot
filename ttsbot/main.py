import logging
from typing import cast

from mongopersistence import MongoPersistence
from telegram import (
    Update,
    Bot,
    BotCommandScopeChat,
    BotCommandScopeAllPrivateChats,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    ApplicationBuilder,
    AIORateLimiter,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    InvalidCallbackData,
    TypeHandler,
    filters,
)

from components import (
    TELEGRAM_API_TOKEN,
    DEV_TELEGRAM_API_TOKEN,
    DEV_MODE,
    MONGODB_CONN_STRING,
)
from components.callbacks import (
    start,
    help,
    notify_job_post,
    registeration_conv_handler,
    settings_conv_handler,
    admin_handlers,
)
from components.utils import (
    ADMIN_USER_CHAT_IDS,
    ERROR_CHANNEL_CHAT_ID,
    JOB_POST_CHANNEL_CHAT_ID,
    build_command_list,
    error_handler,
    get_dtm_str,
    handle_invalid_button,
    top_handler,
    unpin_message_onclick,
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
    """Initialize the app with the given Application instance."""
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
    """Stop the application and send a shutdown message to the developer's telegram channel."""
    bot = cast(Bot, app.bot)
    
    if not DEV_MODE:
        await bot.send_message(
            chat_id=ERROR_CHANNEL_CHAT_ID,
            text=f"<strong>{get_dtm_str()}\n\nShutting down...</strong>",
            parse_mode=ParseMode.HTML,
        )

def main():
    """Set up and run the main application."""
    if not DEV_MODE:
        telegram_api_token = TELEGRAM_API_TOKEN
    else:
        telegram_api_token = DEV_TELEGRAM_API_TOKEN
        
    mongopersistence = MongoPersistence(
        mongo_url=MONGODB_CONN_STRING,
        db_name="ttsbot_db",
        name_col_user_data="user_data",
        name_col_chat_data="chat_data",
        name_col_bot_data="bot_data",
        create_col_if_not_exist=True,
        ignore_general_data=["cache"],
        load_on_flush=False,
    )
    app = (
        ApplicationBuilder()
        .token(telegram_api_token)
        .post_init(post_init)
        .post_stop(post_stop)
        .arbitrary_callback_data(True)
        .persistence(mongopersistence)
        .rate_limiter(AIORateLimiter(max_retries=10))
        .build()
    )

    # Handle updates first before any other handler is checked
    app.add_handler(TypeHandler(Update, top_handler), group=-2)

    # Admin handlers
    app.add_handlers(admin_handlers)
    
    # Command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help))

    # Message handler
    app.add_handler(
        MessageHandler(
            filters.Chat(JOB_POST_CHANNEL_CHAT_ID)
            & filters.UpdateType.CHANNEL_POST
            & ~filters.IS_AUTOMATIC_FORWARD,
            notify_job_post,
            block=False,
        )
    )
    
    # Callback query handler
    app.add_handler(
        CallbackQueryHandler(handle_invalid_button, pattern=InvalidCallbackData)
    )
    app.add_handler(CallbackQueryHandler(unpin_message_onclick, pattern="UNPIN_ONCLICK"))

    # Conversational handlers
    app.add_handler(registeration_conv_handler)
    app.add_handler(settings_conv_handler)

    # Error handler
    app.add_error_handler(error_handler)
    
    # Start polling for updates
    app.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)


# Main entry point for script execution
if __name__ == "__main__":
    main()