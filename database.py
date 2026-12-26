from typing import Optional

from pymongo import ASCENDING, DESCENDING, AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings


class DatabaseManager:
    client: Optional[AsyncMongoClient] = None
    db: Optional[AsyncDatabase] = None


db_manager = DatabaseManager()


async def connect_db() -> AsyncDatabase:
    if db_manager.db is not None:
        return db_manager.db
    settings = get_settings()
    db_manager.client = AsyncMongoClient(settings.mongodb_uri, serverSelectionTimeoutMS=5000)
    db_manager.db = db_manager.client[settings.mongodb_db_name]
    await ensure_indexes(db_manager.db)
    return db_manager.db


async def close_db() -> None:
    if db_manager.client is not None:
        await db_manager.client.close()
        db_manager.client = None
        db_manager.db = None


async def ensure_indexes(db: AsyncDatabase) -> None:
    await db["users"].create_index([("email", ASCENDING)], unique=True)
    await db["brand_kits"].create_index([("user_id", ASCENDING)])
    await db["campaigns"].create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
    await db["assets"].create_index([("user_id", ASCENDING), ("campaign_id", ASCENDING)])
    await db["content_versions"].create_index(
        [("campaign_id", ASCENDING), ("section", ASCENDING), ("item_id", ASCENDING), ("version_number", DESCENDING)]
    )
    await db["generation_jobs"].create_index([("user_id", ASCENDING), ("campaign_id", ASCENDING), ("created_at", DESCENDING)])
    await db["campaign_metrics"].create_index(
        [("user_id", ASCENDING), ("campaign_id", ASCENDING), ("recorded_on", DESCENDING)]
    )
    await db["knowledge_chunks"].create_index([("faiss_id", ASCENDING)], unique=True)
    await db["knowledge_chunks"].create_index([("scope", ASCENDING), ("user_id", ASCENDING)])
    await db["campaign_translations"].create_index([("user_id", ASCENDING), ("campaign_id", ASCENDING), ("language", ASCENDING)])
    await db["advertisement_evaluations"].create_index([("user_id", ASCENDING), ("campaign_id", ASCENDING), ("created_at", DESCENDING)])
    await db["competitor_analyses"].create_index([("user_id", ASCENDING), ("campaign_id", ASCENDING), ("created_at", DESCENDING)])
    await db["assistant_conversations"].create_index([("user_id", ASCENDING), ("campaign_id", ASCENDING), ("updated_at", DESCENDING)])
    await db["assistant_messages"].create_index([("conversation_id", ASCENDING), ("created_at", ASCENDING)])
    await db["ab_experiments"].create_index([("user_id", ASCENDING), ("campaign_id", ASCENDING), ("created_at", DESCENDING)])
    await db["ab_variants"].create_index([("experiment_id", ASCENDING)])
    await db["performance_records"].create_index([("user_id", ASCENDING), ("experiment_id", ASCENDING), ("recorded_at", DESCENDING)])


def get_db() -> AsyncDatabase:
    if db_manager.db is None:
        raise RuntimeError("Database is not initialized")
    return db_manager.db
