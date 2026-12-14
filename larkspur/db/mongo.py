"""MongoDB access for the audit trail and notification outbox."""
from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database

from larkspur.config import get_settings


@lru_cache
def get_mongo_client() -> MongoClient:
    settings = get_settings()
    return MongoClient(settings.mongo_url.get_secret_value(), tz_aware=True, serverSelectionTimeoutMS=5000)


def get_mongo_db() -> Database:
    return get_mongo_client()[get_settings().mongo_database]
