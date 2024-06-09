import os

from dotenv import load_dotenv

load_dotenv()

# Environment Variables
BOT_API_TOKEN: str = os.getenv("BOT_API_TOKEN")
"""The Telegram API Token used to authenticate and interact with Telegram Bot API."""

DEV_BOT_API_TOKEN: str = os.getenv("DEV_BOT_API_TOKEN")
"""
The Telegram API Token used specifically for testing purposes to separate tesing interactions from
production ones.
"""

DEV_MODE: bool = os.getenv("DEV_MODE") == "True"
"""
A boolean constant that determines whether the code execution is in test mode or production level:
- `True`: Indicates that the code is running in test mode.
- `False`: Indicates that the code is running in production mode.
"""

MONGODB_CONN_STRING: str = os.getenv("MONGODB_CONN_STRING")
"""The MongoDB Connection String used to connect to the database."""

MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE")
"""The name of the database to connect to."""
