import logging
from typing import cast

from telegram import (
    Update,
    Bot,
    BotCommandScopeAllPrivateChats,
)
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    TypeHandler,
    filters,
)
from telegram.constants import ParseMode

from components import (
    TELEGRAM_API_TOKEN,
    TEST_TELEGRAM_API_TOKEN,
    TEST_MODE,
)
from components.callbacks import (
    start,
    help,
    notify_job_post,
    registeration_conv_handler,
    settings_conv_handler,
)
from components.utils import (
    ERROR_CHANNEL_CHAT_ID,
    BOT_DESCRIPTION_TEXT,
    BOT_ABOUT_TEXT,
    build_commad_list,
    error_handler,
    get_dtm_str,
    preliminary_checks,
    raise_app_handler_stop,
    JOB_POST_CHANNEL_CHAT_ID,
)

# Enable logging
if not TEST_MODE:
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

    if not TEST_MODE:
        await bot.send_message(
            ERROR_CHANNEL_CHAT_ID,
            f"<strong>{get_dtm_str()}\n\nStarting...</strong>",
            parse_mode=ParseMode.HTML,
        )

    # Set commands
    await bot.set_my_commands(
        build_commad_list(private=True),
        scope=BotCommandScopeAllPrivateChats(),
    )

    # Set description text
    await bot.set_my_description(BOT_DESCRIPTION_TEXT)

    # Set about text
    await bot.set_my_short_description(BOT_ABOUT_TEXT)

async def post_stop(app: Application) -> None:
    """Stop the application and send a shutdown message to the developer's telegram channel."""
    bot = cast(Bot, app.bot)
    
    if not TEST_MODE:
        await bot.send_message(
            ERROR_CHANNEL_CHAT_ID,
            f"<strong>{get_dtm_str()}\n\nShutting down...</strong>",
            parse_mode=ParseMode.HTML,
        )

def main():
    """Set up and run the main application"""
    if not TEST_MODE:
        telegram_api_token = TELEGRAM_API_TOKEN
    else:
        telegram_api_token = TEST_TELEGRAM_API_TOKEN
        
    app = (
        ApplicationBuilder()
        .token(telegram_api_token)
        .post_init(post_init)
        .post_stop(post_stop)
        .build()
    )

    # Respond to updates only from channel subscribers
    app.add_handler(TypeHandler(Update, preliminary_checks), group=-2)

    # Don't handle messages that were sent in the error channel
    app.add_handler(
        MessageHandler(filters.Chat(chat_id=ERROR_CHANNEL_CHAT_ID), raise_app_handler_stop),
        group=-2,
    )

    # Command handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help))

    # Message handler
    app.add_handler(
        MessageHandler(
            filters.Chat(chat_id=JOB_POST_CHANNEL_CHAT_ID)
            & filters.UpdateType.CHANNEL_POST
            & ~filters.IS_AUTOMATIC_FORWARD,
            notify_job_post,
        )
    )

    # Conversational handlers
    app.add_handler(registeration_conv_handler)
    app.add_handler(settings_conv_handler)

    # Error handler
    app.add_error_handler(error_handler)
    
    # Run the application to start polling for updates
    app.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)

if __name__ == "__main__":
    main()