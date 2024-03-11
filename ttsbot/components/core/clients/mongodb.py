from motor.motor_asyncio import AsyncIOMotorClient
from components import config


mongoclient = AsyncIOMotorClient(config.MONGODB_CONN_STRING)