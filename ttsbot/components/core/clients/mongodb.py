import motor
from motor.motor_asyncio import AsyncIOMotorClient
from retry import retry

from components import config

MAX_RETRIES = 10
RETRY_WAIT = 2

@retry(exceptions=Exception, tries=MAX_RETRIES, delay=RETRY_WAIT)
def connect_to_mongodb():
    """
    Connect to MongoDB using the provided connection string and return the client object.
    """
    client = AsyncIOMotorClient(config.MONGODB_CONN_STRING)
    
    return client