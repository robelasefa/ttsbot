from pathlib import Path

import dotenv

env_file = Path(__file__).parent.resolve() / ".env"
config_env = dotenv.dotenv_values(env_file)

MONGODB_CONN_STRING: str = config_env["MONGODB_CONN_STRING"]
"""The MongoDB Connection String used to connect to the database."""

MONGODB_DATABASE: str = config_env["MONGODB_DATABASE"]
"""The name of the database to connect to."""

BOT_API_TOKEN: str = config_env["BOT_API_TOKEN"]
"""The Telegram API Token used to authenticate and interact with Telegram Bot API."""

DEV_BOT_API_TOKEN: str = config_env["DEV_BOT_API_TOKEN"]
"""
The Telegram API Token used specifically for testing purposes to separate tesing interactions from
production ones.
"""

DEV_MODE: bool = config_env["DEV_MODE"] == "True"
"""
A boolean constant that determines whether the code execution is in test mode or production level:
- `True`: Indicates that the code is running in test mode.
- `False`: Indicates that the code is running in production mode.
"""
