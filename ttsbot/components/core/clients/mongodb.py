from motor.motor_asyncio import AsyncIOMotorClient
from retry import retry

from components import MONGODB_CONN_STRING


MAX_RETRIES = 10
RETRY_WAIT = 2

@retry(exceptions=Exception, tries=MAX_RETRIES, delay=RETRY_WAIT)
def connect_to_mongodb():
    """
    Connect to MongoDB using the provided connection string and return the client object.
    """
    mongodb_client = AsyncIOMotorClient(MONGODB_CONN_STRING)
    
    return mongodb_client