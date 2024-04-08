import asyncio
import uvicorn
import logging
from typing import cast
from http import HTTPStatus
from asgiref.wsgi import WsgiToAsgi

from flask import Flask, Response, make_response, request
from telegram import (
    Update,
    Bot,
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
    PORT,
    WEBHOOK_URL,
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
    JOB_POST_CHANNEL_CHAT_ID,
    build_command_list,
    error_handler,
    get_dtm_str,
    handle_invalid_button,
    top_handler,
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
    
async def post_stop(app: Application) -> None:
    """Stop the application and send a shutdown message to the developer's telegram channel."""
    bot = cast(Bot, app.bot)
    
    if not DEV_MODE:
        await bot.send_message(
            chat_id=ERROR_CHANNEL_CHAT_ID,
            text=f"<strong>{get_dtm_str()}\n\nShutting down...</strong>",
            parse_mode=ParseMode.HTML,
        )

async def main():
    """Set up and run the main application."""
    if not DEV_MODE:
        telegram_api_token = TELEGRAM_API_TOKEN
    else:
        telegram_api_token = DEV_TELEGRAM_API_TOKEN
        
    app = (
        ApplicationBuilder()
        .token(telegram_api_token)
        .updater(None)
        .post_init(post_init)
        .post_stop(post_stop)
        .arbitrary_callback_data(True)
        .rate_limiter(AIORateLimiter(max_retries=10))
        .build()
    )

    # Handle updates first before any other handler is checked
    app.add_handler(TypeHandler(Update, top_handler), group=-2)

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
    
    # Callback query handler
    app.add_handler(
        CallbackQueryHandler(handle_invalid_button, pattern=InvalidCallbackData)
    )

    # Conversational handlers
    app.add_handler(registeration_conv_handler)
    app.add_handler(settings_conv_handler)

    # Error handler
    app.add_error_handler(error_handler)
    
    # Set the webhook URL with the Telegram Bot API
    await cast(Bot, app.bot).set_webhook(
        url=f"{WEBHOOK_URL}/telegram",
        allowed_updates=Update.ALL_TYPES,
    )

    # Flask application instance
    flaskapp = Flask(__name__)

    @flaskapp.post("/telegram")
    async def telegram() -> Response:
        """Handle incoming Telegram updates by putting them into the `update_queue`"""
        try:
            await app.update_queue.put(Update.de_json(data=request.json, bot=app.bot))
            return Response(status=HTTPStatus.OK)
        except Exception as exc:
            logger.exception(f"Error processing update: {exc}")
            return Response(status=HTTPStatus.INTERNAL_SERVER_ERROR)
    
    @flaskapp.get("/healthcheck")
    async def health() -> Response:
        """Respond to health check requests with a JSON object."""
        response = make_response(
            "<h1 style='color:green; text-align:center;'>The bot is still running fine :)</h1>",
            HTTPStatus.OK
        )
        response.mimetype = "text/html"
        return response

    # Create an Uvicorn ASGI server instance
    webserver = uvicorn.Server(
        config=uvicorn.Config(
            app=WsgiToAsgi(flaskapp),
            port=PORT,
            use_colors=False,
            # Host configuration to be determined during deployment
            host="0.0.0.0",
        )
    )

    # Run application and webserver together
    async with app:
        await app.start()
        await webserver.serve()
        await app.stop()

# Main entry point for script execution
if __name__ == "__main__":
    asyncio.run(main())