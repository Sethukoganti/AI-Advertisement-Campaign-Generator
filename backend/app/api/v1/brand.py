from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.database import get_db
from app.core.errors import AppError

router = APIRouter(prefix="/brand", tags=["brand"], dependencies=[Depends(rate_limit)])


class BrandKitPayload(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    logo_asset_id: Optional[str] = None
    extracted_colors: List[str] = Field(default_factory=list)
    primary_color: Optional[str] = None
    accent_color: Optional[str] = None
    voice_notes: str = Field(default="", max_length=1000)
    website: Optional[str] = Field(default=None, max_length=200)


class BrandKitResponse(BrandKitPayload):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime


def _to_brand_response(doc: dict) -> BrandKitResponse:
    return BrandKitResponse(
        id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        name=doc["name"],
        logo_asset_id=doc.get("logo_asset_id"),
        extracted_colors=doc.get("extracted_colors", []),
        primary_color=doc.get("primary_color"),
        accent_color=doc.get("accent_color"),
        voice_notes=doc.get("voice_notes", ""),
        website=doc.get("website"),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


@router.get("/", response_model=List[BrandKitResponse])
async def list_brand_kits(
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[BrandKitResponse]:
    docs = await db["brand_kits"].find({"user_id": current_user["_id"]}).to_list(length=50)
    return [_to_brand_response(d) for d in docs]


@router.post("/", response_model=BrandKitResponse, status_code=201)
async def create_brand_kit(
    payload: BrandKitPayload,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> BrandKitResponse:
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["_id"],
        **payload.model_dump(),
        "created_at": now,
        "updated_at": now,
    }
    res = await db["brand_kits"].insert_one(doc)
    doc["_id"] = res.inserted_id
    return _to_brand_response(doc)


@router.delete("/{brand_id}", status_code=204)
async def delete_brand_kit(
    brand_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> None:
    oid = parse_object_id(brand_id, "brand_id")
    res = await db["brand_kits"].delete_one({"_id": oid, "user_id": current_user["_id"]})
    if res.deleted_count == 0:
        raise AppError("NOT_FOUND", "Brand kit not found", status_code=404)
