import io
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Tuple

import bcrypt
import jwt
from PIL import Image, ImageOps

from app.core.config import get_settings
from app.core.errors import AppError

ALLOWED_IMAGE_FORMATS: Dict[str, Tuple[str, str]] = {
    "JPEG": ("image/jpeg", ".jpg"),
    "PNG": ("image/png", ".png"),
    "WEBP": ("image/webp", ".webp"),
}


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(subject: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> str:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        sub = payload.get("sub")
        if not sub:
            raise AppError("INVALID_TOKEN", "Token missing subject", status_code=401)
        return str(sub)
    except jwt.ExpiredSignatureError as exc:
        raise AppError("TOKEN_EXPIRED", "Session expired, please log in again", status_code=401) from exc
    except jwt.PyJWTError as exc:
        raise AppError("INVALID_TOKEN", "Invalid authentication token", status_code=401) from exc


def _detect_magic_format(data: bytes) -> str:
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "WEBP"
    raise AppError("UNSUPPORTED_FILE_TYPE", "Only JPG, PNG, and WEBP images are allowed", status_code=400)


def sanitize_and_process_image(
    raw_bytes: bytes,
    max_bytes: int,
    dest_dir: Path,
) -> dict:
    if not raw_bytes:
        raise AppError("EMPTY_FILE", "Uploaded file is empty", status_code=400)
    if len(raw_bytes) > max_bytes:
        raise AppError("FILE_TOO_LARGE", f"File exceeds {max_bytes // (1024 * 1024)}MB limit", status_code=413)

    magic_fmt = _detect_magic_format(raw_bytes)

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if (img.format or "").upper() != magic_fmt:
                raise AppError("UNSUPPORTED_FILE_TYPE", "Image header mismatch", status_code=400)
            normalized = ImageOps.exif_transpose(img)
            if magic_fmt == "JPEG" and normalized.mode not in ("RGB", "L"):
                normalized = normalized.convert("RGB")
            elif magic_fmt in ("PNG", "WEBP") and normalized.mode not in ("RGB", "RGBA"):
                normalized = normalized.convert("RGBA")

            width, height = normalized.size
            colors = extract_dominant_colors(normalized, count=5)

            mime_type, ext = ALLOWED_IMAGE_FORMATS[magic_fmt]
            safe_name = f"{uuid.uuid4().hex}{ext}"
            dest_dir.mkdir(parents=True, exist_ok=True)
            out_path = dest_dir / safe_name

            # Re-encode without EXIF/metadata
            save_kwargs = {"quality": 92} if magic_fmt in ("JPEG", "WEBP") else {"optimize": True}
            clean_img = Image.new(normalized.mode, normalized.size)
            pixels = normalized.get_flattened_data() if hasattr(normalized, "get_flattened_data") else normalized.getdata()
            clean_img.putdata(list(pixels))
            clean_img.save(out_path, format=magic_fmt, **save_kwargs)

            return {
                "filename": safe_name,
                "storage_path": str(out_path),
                "mime_type": mime_type,
                "size_bytes": out_path.stat().st_size,
                "width": width,
                "height": height,
                "dominant_colors": colors,
            }
    except AppError:
        raise
    except Exception as exc:
        raise AppError("INVALID_IMAGE", "Uploaded file is not a valid image", status_code=400) from exc


def extract_dominant_colors(img: Image.Image, count: int = 5) -> List[str]:
    thumb = img.convert("RGB")
    thumb.thumbnail((96, 96))
    quantized = thumb.quantize(colors=count, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette() or []
    counts = sorted(quantized.getcolors() or [], reverse=True)
    hex_colors: List[str] = []
    for _, idx in counts[:count]:
        base = idx * 3
        if base + 2 < len(palette):
            r, g, b = palette[base], palette[base + 1], palette[base + 2]
            hex_colors.append(f"#{r:02X}{g:02X}{b:02X}")
    return hex_colors
