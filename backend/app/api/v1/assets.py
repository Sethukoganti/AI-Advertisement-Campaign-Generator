from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.config import UPLOADS_DIR, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import sanitize_and_process_image
from app.schemas.asset import AssetResponse

router = APIRouter(prefix="/assets", tags=["assets"], dependencies=[Depends(rate_limit)])


def _to_asset_response(doc: dict) -> AssetResponse:
    asset_id = str(doc["_id"])
    return AssetResponse(
        id=asset_id,
        user_id=str(doc["user_id"]),
        campaign_id=str(doc["campaign_id"]) if doc.get("campaign_id") else None,
        kind=doc["kind"],
        original_filename=doc["original_filename"],
        mime_type=doc["mime_type"],
        size_bytes=doc["size_bytes"],
        width=doc["width"],
        height=doc["height"],
        dominant_colors=doc.get("dominant_colors", []),
        url=f"/api/v1/assets/{asset_id}/file",
        created_at=doc["created_at"],
    )


@router.post("/upload", response_model=AssetResponse, status_code=201)
async def upload_asset(
    file: UploadFile = File(...),
    kind: Literal["product_photo", "logo"] = Form("product_photo"),
    campaign_id: Optional[str] = Form(default=None),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> AssetResponse:
    settings = get_settings()
    raw = await file.read()
    user_dir = UPLOADS_DIR / str(current_user["_id"])
    processed = sanitize_and_process_image(raw, settings.max_upload_bytes, user_dir)

    campaign_oid = parse_object_id(campaign_id, "campaign_id") if campaign_id else None
    doc = {
        "user_id": current_user["_id"],
        "campaign_id": campaign_oid,
        "kind": kind,
        "original_filename": Path(file.filename or "upload").name[:120],
        "storage_path": processed["storage_path"],
        "mime_type": processed["mime_type"],
        "size_bytes": processed["size_bytes"],
        "width": processed["width"],
        "height": processed["height"],
        "dominant_colors": processed["dominant_colors"],
        "created_at": datetime.now(timezone.utc),
    }
    res = await db["assets"].insert_one(doc)
    doc["_id"] = res.inserted_id
    return _to_asset_response(doc)


@router.get("/{asset_id}/file")
async def get_asset_file(
    asset_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> FileResponse:
    oid = parse_object_id(asset_id, "asset_id")
    asset = await db["assets"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not asset:
        raise AppError("NOT_FOUND", "Asset not found", status_code=404)
    file_path = Path(asset["storage_path"])
    if not file_path.exists():
        raise AppError("FILE_MISSING", "Asset file missing on disk", status_code=404)
    return FileResponse(path=file_path, media_type=asset["mime_type"])


@router.delete("/{asset_id}", status_code=204)
async def delete_asset(
    asset_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> None:
    oid = parse_object_id(asset_id, "asset_id")
    asset = await db["assets"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not asset:
        raise AppError("NOT_FOUND", "Asset not found", status_code=404)
    file_path = Path(asset["storage_path"])
    if file_path.exists():
        file_path.unlink(missing_ok=True)
    await db["assets"].delete_one({"_id": oid, "user_id": current_user["_id"]})
