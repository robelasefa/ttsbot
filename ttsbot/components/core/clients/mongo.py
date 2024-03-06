from pymongo import MongoClient
from mongopersistence import MongoPersistence

from components import config


mongoclient = MongoClient(config.MONGODB_CONN_STRING)
mongopersistence = MongoPersistence(
    mongo_url=config.MONGODB_CONN_STRING,
    db_name="ttsbot-db",
    name_col_user_data="user-data",
    name_col_chat_data="chat-data",
    name_col_bot_data="bot-data",
    create_col_if_not_exist=True,
    ignore_general_data=["cache"],
)