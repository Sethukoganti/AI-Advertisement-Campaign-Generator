from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.api.deps import get_current_user, rate_limit
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    UserPreferences,
    UserPublic,
    UserUpdateRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(rate_limit)])


def _to_public_user(doc: dict) -> UserPublic:
    return UserPublic(
        id=str(doc["_id"]),
        email=doc["email"],
        full_name=doc["full_name"],
        preferences=UserPreferences(**doc.get("preferences", {})),
        created_at=doc["created_at"],
    )


@router.post("/register", response_model=AuthResponse, status_code=201)
async def register(payload: RegisterRequest, db: AsyncDatabase = Depends(get_db)) -> AuthResponse:
    settings = get_settings()
    email = payload.email.lower().strip()
    existing = await db["users"].find_one({"email": email})
    if existing:
        raise AppError("EMAIL_EXISTS", "An account with this email already exists", status_code=409)

    now = datetime.now(timezone.utc)
    doc = {
        "email": email,
        "password_hash": hash_password(payload.password),
        "full_name": payload.full_name.strip(),
        "preferences": {
            "theme": "system",
            "default_currency": settings.default_currency,
        },
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = await db["users"].insert_one(doc)
    except DuplicateKeyError as exc:
        raise AppError("EMAIL_EXISTS", "An account with this email already exists", status_code=409) from exc

    doc["_id"] = res.inserted_id
    token = create_access_token(str(res.inserted_id))
    return AuthResponse(access_token=token, user=_to_public_user(doc))


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: AsyncDatabase = Depends(get_db)) -> AuthResponse:
    email = payload.email.lower().strip()
    user = await db["users"].find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password", status_code=401)
    token = create_access_token(str(user["_id"]))
    return AuthResponse(access_token=token, user=_to_public_user(user))


@router.get("/me", response_model=UserPublic)
async def me(current_user: dict = Depends(get_current_user)) -> UserPublic:
    return _to_public_user(current_user)


@router.patch("/me", response_model=UserPublic)
async def update_me(
    payload: UserUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> UserPublic:
    updates: dict = {"updated_at": datetime.now(timezone.utc)}
    if payload.full_name is not None:
        updates["full_name"] = payload.full_name.strip()
    if payload.preferences is not None:
        updates["preferences"] = payload.preferences.model_dump()

    await db["users"].update_one({"_id": current_user["_id"]}, {"$set": updates})
    updated = await db["users"].find_one({"_id": current_user["_id"]})
    return _to_public_user(updated)
