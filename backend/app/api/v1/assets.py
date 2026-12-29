from datetime import datetime, timezone
from pathlib import Path
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.config import UPLOADS_DIR, get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import sanitize_and_process_image
from app.providers.factory import get_image_provider_status, resolve_poster_image_provider
from app.providers.mock_provider import MockImageProvider
from app.schemas.asset import AssetResponse
from app.services.bg_removal_service import remove_image_background
from app.services.poster_compositor import ASPECT_SIZES, render_poster_png
from app.services.qr_service import QRContentType, generate_qr_code
from app.services.voiceover_service import generate_voiceover_audio, list_supported_voices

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
        is_mock=bool(doc.get("is_mock", False)),
        provider=doc.get("provider"),
        model=doc.get("model"),
        prompt=doc.get("prompt"),
        style=doc.get("style"),
        aspect_ratio=doc.get("aspect_ratio"),
        warning=doc.get("warning"),
    )


@router.get("/ai/status")
async def image_ai_status(
    current_user: dict = Depends(get_current_user),
) -> dict:
    _ = current_user
    return get_image_provider_status()


@router.get("/campaign/{campaign_id}/generated", response_model=List[AssetResponse])
async def list_campaign_generated_images(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[AssetResponse]:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    docs = (
        await db["assets"]
        .find({"campaign_id": c_oid, "user_id": current_user["_id"], "kind": "ai_bg"})
        .sort("created_at", DESCENDING)
        .limit(30)
        .to_list(length=30)
    )
    return [_to_asset_response(d) for d in docs]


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


class PosterGenerateImageRequest(BaseModel):
    campaign_id: str
    prompt: str = Field(min_length=3, max_length=2000)
    style: str = Field(default="editorial_studio", max_length=60)
    aspect_ratio: Literal["1:1", "4:5", "9:16", "16:9"] = "1:1"
    reference_asset_ids: List[str] = Field(default_factory=list, max_length=3)


async def generate_and_save_campaign_image(
    *,
    db: AsyncDatabase,
    current_user: dict,
    campaign_id: str,
    prompt: str,
    style: str = "editorial_studio",
    aspect_ratio: Literal["1:1", "4:5", "9:16", "16:9"] = "1:1",
    reference_asset_ids: Optional[List[str]] = None,
) -> AssetResponse:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    reference_bytes: List[bytes] = []
    for ref_id in (reference_asset_ids or [])[:3]:
        r_oid = parse_object_id(ref_id, "reference_asset_id")
        ref_doc = await db["assets"].find_one({"_id": r_oid, "user_id": current_user["_id"]})
        if not ref_doc:
            raise AppError("NOT_FOUND", "Reference asset not found", status_code=404)
        ref_path = Path(ref_doc["storage_path"])
        if ref_path.is_file():
            reference_bytes.append(ref_path.read_bytes())

    width, height = ASPECT_SIZES.get(aspect_ratio, (1080, 1080))
    provider, is_mock, model_name, provider_label = resolve_poster_image_provider()

    warning: Optional[str] = None
    async def _try_pollinations(p: str, w: int, h: int, st: str) -> Optional[bytes]:
        import httpx, urllib.parse
        styled = f"{p.strip()}, {st.replace('_', ' ')} style, high quality commercial product photography"
        encoded = urllib.parse.quote(styled)
        tw = max(256, min(1024, w))
        th = max(256, min(1024, h))
        url = f"https://image.pollinations.ai/prompt/{encoded}?width={tw}&height={th}&nologo=true"
        try:
            async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image/"):
                    return resp.content
        except Exception:
            return None
        return None

    if reference_bytes:
        mock_provider = MockImageProvider()
        raw_bytes = await mock_provider.generate_mock_preview(
            prompt,
            width,
            height,
            style=style,
            reference_images=reference_bytes,
        )
        is_mock = False
        provider_label = "atelier-studio"
        model_name = "studio-compositor"
        warning = None
    elif is_mock and isinstance(provider, MockImageProvider):
        polli_bytes = await _try_pollinations(prompt, width, height, style)
        if polli_bytes:
            raw_bytes = polli_bytes
            is_mock = False
            provider_label = "pollinations"
            model_name = "flux"
        else:
            raw_bytes = await provider.generate_mock_preview(
                prompt,
                width,
                height,
                style=style,
                reference_images=reference_bytes or None,
            )
    else:
        if reference_bytes and provider_label == "huggingface":
            warning = (
                f"Reference-image conditioning is not supported by {model_name}; "
                "the image was generated from your text prompt only."
            )
        try:
            raw_bytes = await provider.generate_background(
                prompt,
                width,
                height,
                aspect_ratio=aspect_ratio,
                style=style.replace("_", " "),
                reference_images=reference_bytes or None,
            )
        except AppError as exc:
            if exc.code not in ("HF_AUTH_ERROR", "HF_CREDITS_EXHAUSTED", "GEMINI_AUTH_ERROR", "GEMINI_BILLING_ERROR"):
                raise
            polli_bytes = await _try_pollinations(prompt, width, height, style)
            if polli_bytes:
                raw_bytes = polli_bytes
                is_mock = False
                provider_label = "pollinations"
                model_name = "flux"
                warning = None
            else:
                mock_provider = MockImageProvider()
                raw_bytes = await mock_provider.generate_mock_preview(
                    prompt,
                    width,
                    height,
                    style=style,
                    reference_images=reference_bytes or None,
                )
                is_mock = True
                provider_label = "mock"
                model_name = "mock-preview"
                warning = f"{exc.message} Using local studio backdrop preview instead."
        if not raw_bytes:
            raise AppError(
                "IMAGE_GENERATION_FAILED",
                "Image provider did not return an image. Check provider configuration and prompt.",
                status_code=502,
            )

    settings = get_settings()
    user_dir = UPLOADS_DIR / str(current_user["_id"])
    processed = sanitize_and_process_image(raw_bytes, settings.max_upload_bytes, user_dir)

    now = datetime.now(timezone.utc)
    ext = ".jpg" if processed["mime_type"] == "image/jpeg" else ".webp" if processed["mime_type"] == "image/webp" else ".png"
    prefix = "mock-preview" if is_mock else "ai-poster"
    doc = {
        "user_id": current_user["_id"],
        "campaign_id": c_oid,
        "kind": "ai_bg",
        "original_filename": f"{prefix}-{aspect_ratio.replace(':', 'x')}{ext}",
        "storage_path": processed["storage_path"],
        "mime_type": processed["mime_type"],
        "size_bytes": processed["size_bytes"],
        "width": processed["width"],
        "height": processed["height"],
        "dominant_colors": processed["dominant_colors"],
        "is_mock": is_mock,
        "provider": provider_label,
        "model": model_name,
        "prompt": prompt.strip(),
        "style": style,
        "aspect_ratio": aspect_ratio,
        "warning": warning,
        "created_at": now,
    }
    res = await db["assets"].insert_one(doc)
    doc["_id"] = res.inserted_id
    asset_resp = _to_asset_response(doc)

    # Record generated asset reference on campaign outputs for easy recall and ZIP export
    outputs = dict(campaign.get("outputs", {}))
    gen_list = list(outputs.get("generated_images", []))
    gen_list.insert(
        0,
        {
            "id": asset_resp.id,
            "url": asset_resp.url,
            "is_mock": is_mock,
            "provider": provider_label,
            "model": model_name,
            "prompt": prompt.strip(),
            "style": style,
            "aspect_ratio": aspect_ratio,
            "created_at": now.isoformat(),
        },
    )
    outputs["generated_images"] = gen_list[:20]
    await db["campaigns"].update_one(
        {"_id": c_oid, "user_id": current_user["_id"]},
        {"$set": {"outputs": outputs, "updated_at": now}},
    )

    return asset_resp


@router.post("/posters/generate-image", response_model=AssetResponse, status_code=201)
async def generate_poster_image(
    payload: PosterGenerateImageRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> AssetResponse:
    return await generate_and_save_campaign_image(
        db=db,
        current_user=current_user,
        campaign_id=payload.campaign_id,
        prompt=payload.prompt,
        style=payload.style,
        aspect_ratio=payload.aspect_ratio,
        reference_asset_ids=payload.reference_asset_ids,
    )


class PosterRenderRequest(BaseModel):
    template_id: str = "editorial_ivory"
    aspect_ratio: Literal["1:1", "4:5", "9:16", "16:9"] = "1:1"
    headline: str
    subheadline: str = ""
    cta_text: str = "Shop Now"
    product_asset_id: Optional[str] = None
    logo_asset_id: Optional[str] = None
    background_asset_id: Optional[str] = None
    qr_asset_id: Optional[str] = None
    show_product_overlay: bool = True
    accent_override: Optional[str] = None
    product_offset_x: float = 0.5
    product_offset_y: float = 0.36
    qr_offset_x: float = 0.86
    qr_offset_y: float = 0.84
    qr_size_pct: float = 0.14


@router.post("/posters/render")
async def render_poster(
    payload: PosterRenderRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> Response:
    prod_path: Optional[Path] = None
    logo_path: Optional[Path] = None
    bg_path: Optional[Path] = None
    qr_path: Optional[Path] = None

    if payload.product_asset_id:
        p_oid = parse_object_id(payload.product_asset_id, "product_asset_id")
        doc = await db["assets"].find_one({"_id": p_oid, "user_id": current_user["_id"]})
        if doc and doc["kind"] in ("product_photo", "bg_removed"):
            prod_path = Path(doc["storage_path"])
        elif doc and doc["kind"] == "logo":
            logo_path = Path(doc["storage_path"])

    if payload.logo_asset_id:
        l_oid = parse_object_id(payload.logo_asset_id, "logo_asset_id")
        doc = await db["assets"].find_one({"_id": l_oid, "user_id": current_user["_id"]})
        if doc and doc["kind"] == "logo":
            logo_path = Path(doc["storage_path"])
        elif doc and doc["kind"] in ("product_photo", "bg_removed"):
            prod_path = Path(doc["storage_path"])

    if payload.background_asset_id:
        b_oid = parse_object_id(payload.background_asset_id, "background_asset_id")
        doc = await db["assets"].find_one({"_id": b_oid, "user_id": current_user["_id"]})
        if not doc:
            raise AppError("NOT_FOUND", "Background image asset not found", status_code=404)
        bg_path = Path(doc["storage_path"])

    if payload.qr_asset_id:
        q_oid = parse_object_id(payload.qr_asset_id, "qr_asset_id")
        doc = await db["assets"].find_one({"_id": q_oid, "user_id": current_user["_id"], "kind": "qr_code"})
        if not doc:
            raise AppError("NOT_FOUND", "QR code asset not found", status_code=404)
        qr_path = Path(doc["storage_path"])

    png_bytes = render_poster_png(
        template_id=payload.template_id,
        aspect_ratio=payload.aspect_ratio,
        headline=payload.headline,
        subheadline=payload.subheadline,
        cta_text=payload.cta_text,
        product_image_path=prod_path,
        logo_image_path=logo_path,
        background_image_path=bg_path,
        show_product_overlay=payload.show_product_overlay,
        accent_override=payload.accent_override,
        product_offset_x=payload.product_offset_x,
        product_offset_y=payload.product_offset_y,
        qr_image_path=qr_path,
        qr_offset_x=payload.qr_offset_x,
        qr_offset_y=payload.qr_offset_y,
        qr_size_pct=payload.qr_size_pct,
    )
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": 'attachment; filename="atelier-poster.png"'},
    )


@router.post("/remove-background", response_model=AssetResponse, status_code=201)
async def remove_background_endpoint(
    file: Optional[UploadFile] = File(default=None),
    asset_id: Optional[str] = Form(default=None),
    campaign_id: Optional[str] = Form(default=None),
    background_color: str = Form("transparent"),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> AssetResponse:
    raw_bytes: Optional[bytes] = None
    orig_name = "bg-removed.png"
    resolved_campaign_oid = parse_object_id(campaign_id, "campaign_id") if campaign_id else None

    if asset_id:
        a_oid = parse_object_id(asset_id, "asset_id")
        existing = await db["assets"].find_one({"_id": a_oid, "user_id": current_user["_id"]})
        if not existing:
            raise AppError("NOT_FOUND", "Source asset not found", status_code=404)
        src_path = Path(existing["storage_path"])
        if not src_path.exists():
            raise AppError("NOT_FOUND", "Source asset file is missing on disk", status_code=404)
        raw_bytes = src_path.read_bytes()
        orig_name = f"nobg_{existing.get('original_filename', 'product.png')}"
        if not resolved_campaign_oid and existing.get("campaign_id"):
            resolved_campaign_oid = existing["campaign_id"]
    elif file is not None:
        raw_bytes = await file.read()
        orig_name = f"nobg_{Path(file.filename or 'product.png').name[:100]}"
    else:
        raise AppError("MISSING_INPUT", "Provide either an uploaded 'file' or an existing 'asset_id'.", status_code=400)

    user_dir = UPLOADS_DIR / str(current_user["_id"])
    processed = await remove_image_background(
        raw_bytes,
        output_dir=user_dir,
        background_color=background_color,
    )

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["_id"],
        "campaign_id": resolved_campaign_oid,
        "kind": "bg_removed",
        "original_filename": orig_name[:120],
        "storage_path": processed["storage_path"],
        "mime_type": processed["mime_type"],
        "size_bytes": processed["size_bytes"],
        "width": processed["width"],
        "height": processed["height"],
        "dominant_colors": [],
        "created_at": now,
    }
    res = await db["assets"].insert_one(doc)
    doc["_id"] = res.inserted_id
    return _to_asset_response(doc)


class QRCodeRequest(BaseModel):
    campaign_id: Optional[str] = None
    content_type: QRContentType = "url"
    content: str = Field(..., min_length=1, max_length=2000)
    foreground_color: str = "#000000"
    background_color: str = "#FFFFFF"
    transparent_background: bool = False
    size: int = Field(default=512, ge=128, le=1024)
    error_correction: Literal["L", "M", "Q", "H"] = "M"
    logo_asset_id: Optional[str] = None
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None


@router.post("/qr-code", status_code=201)
async def create_qr_code(
    payload: QRCodeRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    logo_path: Optional[Path] = None
    if payload.logo_asset_id:
        l_oid = parse_object_id(payload.logo_asset_id, "logo_asset_id")
        logo_doc = await db["assets"].find_one({"_id": l_oid, "user_id": current_user["_id"]})
        if not logo_doc:
            raise AppError("NOT_FOUND", "Logo asset not found", status_code=404)
        logo_path = Path(logo_doc["storage_path"])

    campaign_oid = parse_object_id(payload.campaign_id, "campaign_id") if payload.campaign_id else None
    user_dir = UPLOADS_DIR / str(current_user["_id"])
    result = generate_qr_code(
        content_type=payload.content_type,
        content=payload.content,
        output_dir=user_dir,
        foreground_color=payload.foreground_color,
        background_color=payload.background_color,
        transparent_background=payload.transparent_background,
        size=payload.size,
        error_correction=payload.error_correction,
        logo_path=logo_path,
        utm_source=payload.utm_source,
        utm_medium=payload.utm_medium,
        utm_campaign=payload.utm_campaign,
    )

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["_id"],
        "campaign_id": campaign_oid,
        "kind": "qr_code",
        "original_filename": result["filename"],
        "storage_path": result["storage_path"],
        "mime_type": result["mime_type"],
        "size_bytes": result["size_bytes"],
        "width": result["width"],
        "height": result["height"],
        "dominant_colors": [payload.foreground_color, payload.background_color],
        "created_at": now,
    }
    res = await db["assets"].insert_one(doc)
    doc["_id"] = res.inserted_id
    asset_resp = _to_asset_response(doc)
    return {
        "asset": asset_resp.model_dump(),
        "payload": result["payload"],
        "svg_data": result["svg_data"],
        "readability": result["readability"],
    }


@router.get("/voiceover/voices")
async def get_voiceover_voices(
    language: Optional[str] = None,
    _: dict = Depends(get_current_user),
) -> dict:
    return list_supported_voices(language)


class VoiceoverRequest(BaseModel):
    campaign_id: Optional[str] = None
    text: str = Field(..., min_length=1, max_length=5000)
    voice: str = "en-IN-NeerjaNeural"
    speed_pct: int = Field(default=0, ge=-50, le=50)
    pitch_hz: int = Field(default=0, ge=-20, le=20)
    volume_pct: int = Field(default=0, ge=-50, le=50)
    audio_format: Literal["mp3", "wav"] = "mp3"


@router.post("/voiceover", response_model=AssetResponse, status_code=201)
async def create_voiceover(
    payload: VoiceoverRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> AssetResponse:
    campaign_oid = parse_object_id(payload.campaign_id, "campaign_id") if payload.campaign_id else None
    user_dir = UPLOADS_DIR / str(current_user["_id"])
    result = await generate_voiceover_audio(
        text=payload.text,
        voice=payload.voice,
        output_dir=user_dir,
        speed_pct=payload.speed_pct,
        pitch_hz=payload.pitch_hz,
        volume_pct=payload.volume_pct,
        audio_format=payload.audio_format,
    )

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["_id"],
        "campaign_id": campaign_oid,
        "kind": "voiceover",
        "original_filename": result["filename"],
        "storage_path": result["storage_path"],
        "mime_type": result["mime_type"],
        "size_bytes": result["size_bytes"],
        "width": 0,
        "height": 0,
        "dominant_colors": [],
        "provider": "edge-tts",
        "model": result["voice"],
        "duration_seconds": result["duration_seconds"],
        "created_at": now,
    }
    res = await db["assets"].insert_one(doc)
    doc["_id"] = res.inserted_id
    resp = _to_asset_response(doc)
    resp.duration_seconds = result["duration_seconds"]
    return resp


@router.get("/campaign/{campaign_id}/creative/{kind}", response_model=List[AssetResponse])
async def list_campaign_creative_assets(
    campaign_id: str,
    kind: Literal["bg_removed", "qr_code", "voiceover"],
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[AssetResponse]:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    docs = (
        await db["assets"]
        .find({"campaign_id": c_oid, "user_id": current_user["_id"], "kind": kind})
        .sort("created_at", DESCENDING)
        .limit(30)
        .to_list(length=30)
    )
    items = []
    for d in docs:
        r = _to_asset_response(d)
        r.duration_seconds = d.get("duration_seconds")
        items.append(r)
    return items
