import logging

from callbacks.admin import admin_handlers
from callbacks.help import help  # pylint: disable=redefined-builtin
from callbacks.joinrequests import join_request_handlers
from callbacks.notify import notify_job_post
from callbacks.profile import profile
from callbacks.register import registeration_conv_handler
from callbacks.settings import settings_conv_handler
from callbacks.start import start
from config import BOT_TOKEN, DEBUG, DEV_BOT_TOKEN, MONGODB_DATABASE, MONGODB_URI
from mongopersistence import MongoPersistence
from telegram import Update
from telegram.ext import (
    AIORateLimiter,
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    InvalidCallbackData,
    MessageHandler,
    TypeHandler,
    filters,
)
from utils.constants import JOB_POST_CHANNEL_CHAT_ID
from utils.error import error_handler
from utils.handlers import (
    delete_message_onclick,
    handle_invalid_button,
    post_init,
    post_stop,
    top_handler,
)

# Enable logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d, %I:%M%p",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


def main():
    """Sets up and runs the main application."""
    # Set Telegram API token
    token = BOT_TOKEN if not DEBUG else DEV_BOT_TOKEN

    # Connect to MongoDB persistence
    mongopersistence = MongoPersistence(
        mongo_url=MONGODB_URI,
        db_name=MONGODB_DATABASE,
        name_col_user_data="user_data",
        name_col_chat_data="chat_data",
        name_col_bot_data="bot_data",
        create_col_if_not_exist=True,
        ignore_general_data=["cache"],
        load_on_flush=False,
    )

    # Build bot application
    application = (
        ApplicationBuilder()
        .token(token)
        .arbitrary_callback_data(True)
        .persistence(mongopersistence)
        .post_init(post_init)
        .post_stop(post_stop)
        .rate_limiter(AIORateLimiter(max_retries=10))
        .build()
    )

    # Priority update handler
    application.add_handler(TypeHandler(Update, top_handler), group=-2)

    # Admin handlers
    application.add_handlers(admin_handlers)

    # Command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("profile", profile))
    application.add_handler(CommandHandler("help", help))

    # Message handler for job post notifications
    application.add_handler(
        MessageHandler(
            filters.Chat(JOB_POST_CHANNEL_CHAT_ID)
            & filters.UpdateType.CHANNEL_POST
            & ~filters.IS_AUTOMATIC_FORWARD,
            notify_job_post,
            block=False,
        )
    )

    # Join request handlers
    application.add_handlers(join_request_handlers)

    # Callback query handlers for specific patterns
    application.add_handler(
        CallbackQueryHandler(handle_invalid_button, pattern=InvalidCallbackData)
    )
    application.add_handler(
        CallbackQueryHandler(delete_message_onclick, pattern="^DELETE_ONCLICK$")
    )

    # Conversation handlers
    application.add_handler(registeration_conv_handler)
    application.add_handler(settings_conv_handler)

    # Error handler
    application.add_error_handler(error_handler)

    # Start polling for updates
    application.run_polling(allowed_updates=Update.ALL_TYPES, close_loop=False)


if __name__ == "__main__":
    main()
