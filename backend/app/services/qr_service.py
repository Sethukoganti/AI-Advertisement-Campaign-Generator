import io
import uuid
from pathlib import Path
from typing import List, Literal, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import qrcode
import qrcode.image.svg
from PIL import Image

from app.core.errors import AppError

QRContentType = Literal[
    "url",
    "landing_page",
    "contact",
    "whatsapp",
    "email",
    "coupon",
    "text",
    "tracking_url",
]

ERROR_LEVELS = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}


def _hex_to_rgb(hex_color: str, fallback: Tuple[int, int, int]) -> Tuple[int, int, int]:
    cleaned = (hex_color or "").strip().lstrip("#")
    if len(cleaned) != 6:
        raise AppError("INVALID_COLOR", f"Invalid hex color '{hex_color}'. Expected #RRGGBB.", status_code=400)
    try:
        return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))
    except ValueError as exc:
        raise AppError("INVALID_COLOR", f"Invalid hex color '{hex_color}'.", status_code=400) from exc


def _relative_luminance(rgb: Tuple[int, int, int]) -> float:
    def _chan(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * _chan(r) + 0.7152 * _chan(g) + 0.0722 * _chan(b)


def contrast_ratio(fg: Tuple[int, int, int], bg: Tuple[int, int, int]) -> float:
    l1 = _relative_luminance(fg)
    l2 = _relative_luminance(bg)
    lighter, darker = max(l1, l2), min(l1, l2)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def build_qr_payload(
    *,
    content_type: QRContentType,
    content: str,
    utm_source: Optional[str] = None,
    utm_medium: Optional[str] = None,
    utm_campaign: Optional[str] = None,
) -> str:
    raw = (content or "").strip()
    if not raw:
        raise AppError("EMPTY_QR_CONTENT", "QR content cannot be empty.", status_code=400)

    if content_type in ("url", "landing_page", "tracking_url"):
        url = raw if raw.startswith(("http://", "https://")) else f"https://{raw}"
        parsed = urlparse(url)
        if not parsed.netloc:
            raise AppError("INVALID_URL", "Please enter a valid URL for the QR code.", status_code=400)
        params = dict(parse_qsl(parsed.query))
        if utm_source:
            params["utm_source"] = utm_source.strip()
        if utm_medium:
            params["utm_medium"] = utm_medium.strip()
        if utm_campaign:
            params["utm_campaign"] = utm_campaign.strip()
        return urlunparse(parsed._replace(query=urlencode(params)))

    if content_type == "whatsapp":
        digits = "".join(ch for ch in raw if ch.isdigit())
        if len(digits) < 7:
            return raw if raw.startswith("https://") else f"https://wa.me/{raw}"
        return f"https://wa.me/{digits}"

    if content_type == "email":
        return raw if raw.lower().startswith("mailto:") else f"mailto:{raw}"

    if content_type == "contact":
        if raw.upper().startswith("BEGIN:VCARD"):
            return raw
        return f"MECARD:N:{raw};;"

    return raw


def check_qr_readability(
    *,
    fg_hex: str,
    bg_hex: str,
    transparent_bg: bool,
    size: int,
    has_logo: bool,
    error_correction: str,
) -> dict:
    fg_rgb = _hex_to_rgb(fg_hex, (0, 0, 0))
    bg_rgb = _hex_to_rgb(bg_hex, (255, 255, 255))
    warnings: List[str] = []

    ratio = contrast_ratio(fg_rgb, bg_rgb)
    if transparent_bg:
        warnings.append("Transparent background selected — ensure the poster area behind the QR code has high contrast.")
    elif ratio < 3.0:
        warnings.append(f"Low foreground/background contrast ({ratio}:1). Recommend >= 4.5:1 for reliable scanning.")

    if size < 160:
        warnings.append(f"QR size ({size}px) is small; print/poster exports should be at least 160px.")

    if has_logo and error_correction != "H":
        warnings.append("Error correction automatically elevated to 'H' to keep QR scannable with a center logo.")

    scannable = (transparent_bg or ratio >= 2.5) and size >= 128
    return {
        "scannable": scannable,
        "contrast_ratio": ratio if not transparent_bg else None,
        "warnings": warnings,
    }


def generate_qr_code(
    *,
    content_type: QRContentType,
    content: str,
    output_dir: Path,
    foreground_color: str = "#000000",
    background_color: str = "#FFFFFF",
    transparent_background: bool = False,
    size: int = 512,
    error_correction: Literal["L", "M", "Q", "H"] = "M",
    logo_path: Optional[Path] = None,
    utm_source: Optional[str] = None,
    utm_medium: Optional[str] = None,
    utm_campaign: Optional[str] = None,
) -> dict:
    if size < 128 or size > 1024:
        raise AppError("INVALID_QR_SIZE", "QR size must be between 128 and 1024 pixels.", status_code=400)

    payload = build_qr_payload(
        content_type=content_type,
        content=content,
        utm_source=utm_source,
        utm_medium=utm_medium,
        utm_campaign=utm_campaign,
    )

    fg_rgb = _hex_to_rgb(foreground_color, (0, 0, 0))
    bg_rgb = _hex_to_rgb(background_color, (255, 255, 255))

    has_logo = bool(logo_path and logo_path.exists())
    effective_ec = "H" if has_logo else error_correction

    readability = check_qr_readability(
        fg_hex=foreground_color,
        bg_hex=background_color,
        transparent_bg=transparent_background,
        size=size,
        has_logo=has_logo,
        error_correction=error_correction,
    )

    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_LEVELS[effective_ec],
        box_size=12,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)

    img = qr.make_image(fill_color=fg_rgb, back_color=bg_rgb).convert("RGBA")
    if transparent_background:
        pixels = img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata()
        new_pixels = [
            (r, g, b, 0) if (r, g, b) == bg_rgb else (r, g, b, 255)
            for (r, g, b, _a) in pixels
        ]
        img.putdata(new_pixels)

    img = img.resize((size, size), Image.Resampling.NEAREST)

    if has_logo and logo_path is not None:
        with Image.open(logo_path) as logo:
            logo_rgba = logo.convert("RGBA")
            max_logo = int(size * 0.20)
            logo_rgba.thumbnail((max_logo, max_logo), Image.Resampling.LANCZOS)
            pad = 8
            plate = Image.new(
                "RGBA",
                (logo_rgba.width + pad * 2, logo_rgba.height + pad * 2),
                (*bg_rgb, 255),
            )
            plate.alpha_composite(logo_rgba, (pad, pad))
            lx = (size - plate.width) // 2
            ly = (size - plate.height) // 2
            img.alpha_composite(plate, (lx, ly))

    svg_factory = qrcode.image.svg.SvgPathImage
    svg_img = qrcode.make(payload, image_factory=svg_factory, error_correction=ERROR_LEVELS[effective_ec], border=2)
    svg_buf = io.BytesIO()
    svg_img.save(svg_buf)
    svg_data = svg_buf.getvalue().decode("utf-8")

    output_dir.mkdir(parents=True, exist_ok=True)
    filename = f"qr_{uuid.uuid4().hex[:12]}.png"
    out_path = output_dir / filename
    png_buf = io.BytesIO()
    img.save(png_buf, format="PNG", optimize=True)
    png_bytes = png_buf.getvalue()
    out_path.write_bytes(png_bytes)

    return {
        "storage_path": str(out_path),
        "mime_type": "image/png",
        "size_bytes": len(png_bytes),
        "width": img.width,
        "height": img.height,
        "filename": filename,
        "payload": payload,
        "svg_data": svg_data,
        "readability": readability,
    }
