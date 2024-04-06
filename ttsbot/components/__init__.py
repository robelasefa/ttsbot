import dotenv
from pathlib import Path


config_dir = Path(__file__).parent.parent.resolve() / "config"
config_env = dotenv.dotenv_values(config_dir / ".env")

MONGODB_CONN_STRING: str = config_env["MONGODB_CONN_STRING"]
"""The MongoDB Connection String used to connect to the database."""

TELEGRAM_API_TOKEN: str = config_env["TELEGRAM_API_TOKEN"]
"""The Telegram API Token used to authenticate and interact with Telegram Bot API."""

TEST_TELEGRAM_API_TOKEN: str = config_env["TEST_TELEGRAM_API_TOKEN"]
"""
The Telegram API Token used specifically for testing purposes to separate tesing interactions from production ones.
"""

TEST_MODE: bool = config_env["TEST_MODE"] == "True"
"""
A boolean constant that determines whether the code execution is in test mode or production level:
- `True`: Indicates that the code is running in test mode.
- `False`: Indicates that the code is running in production mode.
"""

PORT: int = int(config_env.get("PORT", 5000))  # Default port 5000 if not set
"""The port number on which the Flask application will listen for incoming requests."""

WEBHOOK_URL: str = config_env["WEBHOOK_URL"]
"""The URL used for the Telegram Bot webhook."""