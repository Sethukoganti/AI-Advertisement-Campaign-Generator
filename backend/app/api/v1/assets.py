from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.config import UPLOADS_DIR, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import sanitize_and_process_image
from app.schemas.asset import AssetResponse
from app.services.poster_compositor import render_poster_png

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


@router.get("/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> AssetResponse:
    oid = parse_object_id(asset_id, "asset_id")
    asset = await db["assets"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not asset:
        raise AppError("NOT_FOUND", "Asset not found", status_code=404)
    return _to_asset_response(asset)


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


class PosterRenderRequest(BaseModel):
    template_id: str = "editorial_ivory"
    aspect_ratio: Literal["1:1", "4:5", "9:16", "16:9"] = "1:1"
    headline: str
    subheadline: str = ""
    cta_text: str = "Shop Now"
    product_asset_id: Optional[str] = None
    logo_asset_id: Optional[str] = None
    accent_override: Optional[str] = None
    product_offset_x: float = 0.5
    product_offset_y: float = 0.48


@router.post("/posters/render")
async def render_poster(
    payload: PosterRenderRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> Response:
    prod_path: Optional[Path] = None
    logo_path: Optional[Path] = None

    if payload.product_asset_id:
        p_oid = parse_object_id(payload.product_asset_id, "product_asset_id")
        doc = await db["assets"].find_one({"_id": p_oid, "user_id": current_user["_id"]})
        if doc and doc["kind"] == "product_photo":
            prod_path = Path(doc["storage_path"])
        elif doc and doc["kind"] == "logo":
            logo_path = Path(doc["storage_path"])

    if payload.logo_asset_id:
        l_oid = parse_object_id(payload.logo_asset_id, "logo_asset_id")
        doc = await db["assets"].find_one({"_id": l_oid, "user_id": current_user["_id"]})
        if doc and doc["kind"] == "logo":
            logo_path = Path(doc["storage_path"])
        elif doc and doc["kind"] == "product_photo":
            prod_path = Path(doc["storage_path"])

    png_bytes = render_poster_png(
        template_id=payload.template_id,
        aspect_ratio=payload.aspect_ratio,
        headline=payload.headline,
        subheadline=payload.subheadline,
        cta_text=payload.cta_text,
        product_image_path=prod_path,
        logo_image_path=logo_path,
        accent_override=payload.accent_override,
        product_offset_x=payload.product_offset_x,
        product_offset_y=payload.product_offset_y,
    )
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": 'attachment; filename="atelier-poster.png"'},
    )
