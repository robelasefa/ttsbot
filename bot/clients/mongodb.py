from motor.motor_asyncio import AsyncIOMotorClient
from retry import retry

from config import MONGODB_URI

MAX_RETRIES = 10
RETRY_WAIT = 2


@retry(exceptions=Exception, tries=MAX_RETRIES, delay=RETRY_WAIT)
def connect_to_db() -> AsyncIOMotorClient:
    """Establishes a connection to the MongoDB database."""
    return AsyncIOMotorClient(MONGODB_URI)
