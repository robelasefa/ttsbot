import logging
from warnings import filterwarnings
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
from telegram.warnings import PTBUserWarning

from components import config
# from components.core import mongopersistence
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
    members_only,
    raise_app_handler_stop,
    JOB_POST_CHANNEL_CHAT_ID,
)


filterwarnings(action="ignore", message=r".*CallbackQueryHandler", category=PTBUserWarning)

# Enable Logging
if (TEST_MODE := config.TEST_MODE):
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.DEBUG
    )
else:
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
    )
logger = logging.getLogger(__name__)


async def post_init(app: Application) -> None:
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
    bot = cast(Bot, app.bot)
    
    if not TEST_MODE:
        await bot.send_message(
            ERROR_CHANNEL_CHAT_ID,
            f"<strong>{get_dtm_str()}\n\nShutting down...</strong>",
            parse_mode=ParseMode.HTML,
        )

def main():
    if not TEST_MODE:
        telegram_api_token = config.TELEGRAM_API_TOKEN
    else:
        telegram_api_token = config.TEST_TELEGRAM_API_TOKEN
        
    app = (
        ApplicationBuilder()
        .token(telegram_api_token)
        # .persistence(mongopersistence)
        .post_init(post_init)
        .post_stop(post_stop)
        .build()
    )

    # Respond to updates only from channel subscribers
    app.add_handler(TypeHandler(Update, members_only), group=-2)

    # Don't handle messages that were sent in the error channel
    app.add_handler(
        MessageHandler(filters.Chat(chat_id=ERROR_CHANNEL_CHAT_ID), raise_app_handler_stop),
        group=-2,
    )

    # Command Handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help))

    # Message Handler
    app.add_handler(
        MessageHandler(
            filters.Chat(chat_id=JOB_POST_CHANNEL_CHAT_ID)
            & filters.UpdateType.CHANNEL_POST
            & ~filters.IS_AUTOMATIC_FORWARD,
            notify_job_post,
        )
    )

    # Conversational Handlers
    app.add_handler(registeration_conv_handler)
    app.add_handler(settings_conv_handler)

    # Error Handler
    app.add_error_handler(error_handler)
    
    app.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)

if __name__ == "__main__":
    main()