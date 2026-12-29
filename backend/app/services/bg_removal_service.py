import asyncio
import io
import time
import uuid
from pathlib import Path
from typing import Dict, Optional, Tuple

from PIL import Image, ImageOps

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.metrics import BACKGROUND_REMOVAL_DURATION, BACKGROUND_REMOVAL_TOTAL

_session_cache: Dict[str, object] = {}

ALLOWED_IMAGE_MIMES = {"image/png", "image/jpeg", "image/webp"}
MAX_DIMENSION_PX = 4096
INFERENCE_MAX_DIM = 2048


def _get_rembg_session(model_name: str):
    if model_name not in _session_cache:
        from rembg import new_session

        _session_cache[model_name] = new_session(model_name)
    return _session_cache[model_name]


def _parse_background_color(background_color: str) -> Optional[Tuple[int, int, int, int]]:
    val = (background_color or "transparent").strip().lower()
    if val in ("", "transparent", "none"):
        return None
    if val == "white":
        return (255, 255, 255, 255)
    if val == "black":
        return (0, 0, 0, 255)
    cleaned = val.lstrip("#")
    if len(cleaned) != 6:
        raise AppError(
            "INVALID_COLOR",
            "Background color must be 'transparent', 'white', 'black', or a 6-digit hex color like #F6F1E7.",
            status_code=400,
        )
    try:
        r = int(cleaned[0:2], 16)
        g = int(cleaned[2:4], 16)
        b = int(cleaned[4:6], 16)
        return (r, g, b, 255)
    except ValueError as exc:
        raise AppError("INVALID_COLOR", "Invalid hex color format.", status_code=400) from exc


def _validate_and_prepare_image(raw_bytes: bytes, max_bytes: int) -> Image.Image:
    if not raw_bytes:
        raise AppError("EMPTY_IMAGE", "Uploaded image is empty.", status_code=400)
    if len(raw_bytes) > max_bytes:
        raise AppError(
            "FILE_TOO_LARGE",
            f"Image exceeds maximum upload size of {max_bytes // (1024 * 1024)} MB.",
            status_code=400,
        )
    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img.verify()
        img = Image.open(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise AppError("INVALID_IMAGE", "Uploaded file is not a valid image.", status_code=400) from exc

    mime = Image.MIME.get(img.format or "", "")
    if mime not in ALLOWED_IMAGE_MIMES:
        raise AppError(
            "UNSUPPORTED_MIME",
            f"Unsupported image format '{mime or img.format}'. Allowed: PNG, JPEG, WEBP.",
            status_code=400,
        )

    w, h = img.size
    if w < 16 or h < 16:
        raise AppError("IMAGE_TOO_SMALL", "Image dimensions must be at least 16x16 pixels.", status_code=400)
    if w > MAX_DIMENSION_PX or h > MAX_DIMENSION_PX:
        raise AppError(
            "IMAGE_TOO_LARGE",
            f"Image dimensions ({w}x{h}) exceed maximum {MAX_DIMENSION_PX}x{MAX_DIMENSION_PX}.",
            status_code=400,
        )

    normalized = ImageOps.exif_transpose(img).convert("RGBA")
    if max(normalized.size) > INFERENCE_MAX_DIM:
        normalized.thumbnail((INFERENCE_MAX_DIM, INFERENCE_MAX_DIM), Image.Resampling.LANCZOS)
    return normalized


def _process_bg_removal_sync(
    raw_bytes: bytes,
    model_name: str,
    background_color: str,
    output_dir: Path,
    max_bytes: int,
) -> dict:
    from rembg import remove

    rgba_fill = _parse_background_color(background_color)
    img = _validate_and_prepare_image(raw_bytes, max_bytes)
    session = _get_rembg_session(model_name)

    buf_in = io.BytesIO()
    img.save(buf_in, format="PNG")
    removed_bytes = remove(buf_in.getvalue(), session=session)

    fg = Image.open(io.BytesIO(removed_bytes)).convert("RGBA")
    if rgba_fill is not None:
        bg = Image.new("RGBA", fg.size, rgba_fill)
        bg.alpha_composite(fg)
        final_img = bg
    else:
        final_img = fg

    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"bg_removed_{uuid.uuid4().hex[:12]}.png"
    out_path = output_dir / filename
    out_buf = io.BytesIO()
    final_img.save(out_buf, format="PNG", optimize=True)
    png_bytes = out_buf.getvalue()
    out_path.write_bytes(png_bytes)

    return {
        "storage_path": str(out_path),
        "mime_type": "image/png",
        "size_bytes": len(png_bytes),
        "width": final_img.width,
        "height": final_img.height,
        "filename": filename,
    }


async def remove_image_background(
    raw_bytes: bytes,
    *,
    output_dir: Path,
    background_color: str = "transparent",
) -> dict:
    settings = get_settings()
    if not settings.background_removal_enabled:
        raise AppError(
            "BG_REMOVAL_DISABLED",
            "Background removal is disabled in backend configuration.",
            status_code=400,
        )
    model_name = settings.background_removal_model or "u2net"
    start = time.perf_counter()
    try:
        res = await asyncio.to_thread(
            _process_bg_removal_sync,
            raw_bytes,
            model_name,
            background_color,
            output_dir,
            settings.max_upload_bytes,
        )
        BACKGROUND_REMOVAL_TOTAL.labels(model=model_name, status="success").inc()
        BACKGROUND_REMOVAL_DURATION.labels(model=model_name).observe(time.perf_counter() - start)
        return res
    except AppError:
        BACKGROUND_REMOVAL_TOTAL.labels(model=model_name, status="error").inc()
        raise
    except Exception as exc:
        BACKGROUND_REMOVAL_TOTAL.labels(model=model_name, status="error").inc()
        raise AppError(
            "BG_REMOVAL_FAILED",
            f"Background removal failed: {str(exc)[:240]}",
            status_code=500,
        ) from exc
