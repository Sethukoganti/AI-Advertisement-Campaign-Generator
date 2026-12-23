import time
from collections import defaultdict, deque
from typing import Deque, Dict

from bson import ObjectId
from fastapi import Depends, Header, Request
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import decode_access_token


_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)


def parse_object_id(raw_id: str, label: str = "id") -> ObjectId:
    if not ObjectId.is_valid(raw_id):
        raise AppError("INVALID_ID", f"Invalid {label}", status_code=400)
    return ObjectId(raw_id)


async def rate_limit(request: Request) -> None:
    settings = get_settings()
    if settings.rate_limit_per_minute <= 0:
        return
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    bucket = _rate_buckets[client_ip]
    cutoff = now - 60.0
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_per_minute:
        raise AppError("RATE_LIMITED", "Too many requests, please slow down", status_code=429)
    bucket.append(now)


async def get_current_user(
    authorization: str = Header(default=""),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    if not authorization.startswith("Bearer "):
        raise AppError("UNAUTHORIZED", "Missing bearer token", status_code=401)
    token = authorization.removeprefix("Bearer ").strip()
    user_id = decode_access_token(token)
    oid = parse_object_id(user_id, "user_id")
    user = await db["users"].find_one({"_id": oid})
    if not user:
        raise AppError("UNAUTHORIZED", "User not found", status_code=401)
    return user
