import io
import textwrap
from pathlib import Path
from typing import Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageOps

ASPECT_SIZES: Dict[str, Tuple[int, int]] = {
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
}

TEMPLATES: Dict[str, Dict[str, str]] = {
    "editorial_ivory": {"bg": "#F6F1E7", "card": "#FFFCF5", "text": "#1C1A17", "accent": "#7B2D26"},
    "charcoal_gold": {"bg": "#0F0E0C", "card": "#1A1815", "text": "#F3EDE0", "accent": "#D4AF6A"},
    "terracotta_atelier": {"bg": "#7B2D26", "card": "#8C3830", "text": "#FFFCF5", "accent": "#D4AF6A"},
    "minimal_plinth": {"bg": "#EFECE6", "card": "#FFFFFF", "text": "#1A1815", "accent": "#B08D57"},
    "botanical_linen": {"bg": "#E7ECE5", "card": "#F7F9F6", "text": "#1B261C", "accent": "#4F6D52"},
    "bold_headline": {"bg": "#1A1815", "card": "#26231F", "text": "#FFFFFF", "accent": "#E09F3E"},
}


def _has_indic_chars(text: str) -> bool:
    return any(0x0900 <= ord(ch) <= 0x0D7F for ch in text)


def _has_arabic_chars(text: str) -> bool:
    return any(0x0600 <= ord(ch) <= 0x06FF for ch in text)


def _load_font(size: int, text: str = "") -> ImageFont.ImageFont:
    if _has_indic_chars(text):
        candidates = [
            "C:/Windows/Fonts/NirmalaB.ttf",
            "C:/Windows/Fonts/Nirmala.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    elif _has_arabic_chars(text):
        candidates = [
            "C:/Windows/Fonts/tahomabd.ttf",
            "C:/Windows/Fonts/tahoma.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            "C:/Windows/Fonts/georgiab.ttf",
            "C:/Windows/Fonts/NirmalaB.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    cleaned = (hex_color or "#1C1A17").lstrip("#")
    if len(cleaned) != 6:
        return (28, 26, 23)
    try:
        return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))
    except ValueError:
        return (28, 26, 23)


def render_poster_png(
    *,
    template_id: str,
    aspect_ratio: str,
    headline: str,
    subheadline: str,
    cta_text: str,
    product_image_path: Optional[Path] = None,
    logo_image_path: Optional[Path] = None,
    background_image_path: Optional[Path] = None,
    show_product_overlay: bool = True,
    accent_override: Optional[str] = None,
    product_offset_x: float = 0.5,
    product_offset_y: float = 0.36,
    qr_image_path: Optional[Path] = None,
    qr_offset_x: float = 0.86,
    qr_offset_y: float = 0.84,
    qr_size_pct: float = 0.14,
) -> bytes:
    w, h = ASPECT_SIZES.get(aspect_ratio, (1080, 1080))
    tpl = TEMPLATES.get(template_id, TEMPLATES["editorial_ivory"])
    accent = accent_override or tpl["accent"]

    margin = int(min(w, h) * 0.05)
    inner_left = margin
    inner_top = margin
    inner_right = w - margin
    inner_bottom = h - margin
    inner_w = inner_right - inner_left
    inner_h = inner_bottom - inner_top
    pad_x = int(inner_w * 0.055)

    has_bg = bool(background_image_path and background_image_path.exists())

    canvas = Image.new("RGBA", (w, h), tpl["bg"])

    if has_bg and background_image_path is not None:
        with Image.open(background_image_path) as bg_img:
            fitted = ImageOps.fit(
                bg_img.convert("RGBA"),
                (w, h),
                method=Image.Resampling.LANCZOS,
            )
            canvas.alpha_composite(fitted, (0, 0))
        # Subtle bottom gradient scrim so real text layers always remain crisp
        scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        scrim_draw = ImageDraw.Draw(scrim)
        scrim_start = int(h * 0.48)
        for y in range(scrim_start, h, 3):
            progress = (y - scrim_start) / max(1, h - scrim_start)
            alpha = int(205 * (progress ** 1.25))
            scrim_draw.rectangle([0, y, w, y + 3], fill=(15, 14, 12, alpha))
        canvas.alpha_composite(scrim, (0, 0))
        draw = ImageDraw.Draw(canvas)
        # Subtle editorial frame border over full-bleed background
        draw.rectangle(
            [inner_left, inner_top, inner_right, inner_bottom],
            outline=accent,
            width=3,
        )
        text_color = "#FFFFFF"
        sub_color = "#F3EDE0"
        cta_text_color = "#FFFFFF"
    else:
        draw = ImageDraw.Draw(canvas)
        draw.rectangle(
            [inner_left, inner_top, inner_right, inner_bottom],
            fill=tpl["card"],
            outline=accent,
            width=3,
        )
        # Subtle marketing background treatment so the poster reads as an ad
        draw.ellipse([int(w * 0.58), int(h * 0.04), int(w * 1.08), int(h * 0.44)], fill=accent)
        draw.ellipse([int(w * 0.66), int(h * 0.10), int(w * 0.98), int(h * 0.30)], fill=tpl["card"])
        text_color = tpl["text"]
        sub_color = accent
        cta_text_color = tpl["card"]

    # Header bar zone: logo left, availability badge right (no overlap)
    header_top = inner_top + int(min(w, h) * 0.03)
    if logo_image_path and logo_image_path.exists():
        with Image.open(logo_image_path) as logo:
            logo_rgba = logo.convert("RGBA")
            logo_rgba.thumbnail((int(w * 0.14), int(h * 0.085)), Image.Resampling.LANCZOS)
            canvas.alpha_composite(logo_rgba, (inner_left + pad_x, header_top))

    badge_font = _load_font(int(min(w, h) * 0.017))
    badge_text = "NOW AVAILABLE"
    badge_bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
    badge_w = (badge_bbox[2] - badge_bbox[0]) + 34
    badge_h = max(34, (badge_bbox[3] - badge_bbox[1]) + 20)
    badge_x2 = inner_right - pad_x
    badge_x1 = badge_x2 - badge_w
    draw.rounded_rectangle([badge_x1, header_top, badge_x2, header_top + badge_h], radius=badge_h // 2, fill=accent)
    draw.text(
        (badge_x1 + 17, header_top + (badge_h - (badge_bbox[3] - badge_bbox[1])) // 2 - 2),
        badge_text,
        fill=cta_text_color,
        font=badge_font,
    )

    # Compute bottom text block height first so product photo is clamped ABOVE it (never overlaps!)
    combined_copy = f"{headline} {subheadline} {cta_text}"
    title_font = _load_font(int(min(w, h) * 0.05), headline)
    sub_font = _load_font(int(min(w, h) * 0.025), subheadline)
    cta_font = _load_font(int(min(w, h) * 0.024), combined_copy)

    max_wrap_chars = 26 if w >= h else 22
    wrapped_headline = textwrap.fill((headline or "").strip(), width=max_wrap_chars)
    hl_bbox = draw.multiline_textbbox((0, 0), wrapped_headline or " ", font=title_font, spacing=8)
    hl_h = hl_bbox[3] - hl_bbox[1]

    clean_sub = (subheadline or "").strip()[:80]
    sub_h = 0
    if clean_sub:
        wrapped_sub = textwrap.fill(clean_sub, width=44 if w >= h else 36)
        sub_bbox = draw.multiline_textbbox((0, 0), wrapped_sub, font=sub_font, spacing=4)
        sub_h = sub_bbox[3] - sub_bbox[1]
    else:
        wrapped_sub = ""

    cta_label = (cta_text or "Shop Now").strip()[:28]
    cta_bbox = draw.textbbox((0, 0), cta_label, font=cta_font)
    cta_w = max(int(w * 0.24), (cta_bbox[2] - cta_bbox[0]) + 56)
    cta_h = max(int(min(w, h) * 0.058), (cta_bbox[3] - cta_bbox[1]) + 28)

    gap_sm = int(min(w, h) * 0.014)
    gap_md = int(min(w, h) * 0.022)
    bottom_pad = int(min(w, h) * 0.04)

    text_block_h = hl_h + (gap_sm + sub_h if wrapped_sub else 0) + gap_md + cta_h
    text_block_top = inner_bottom - bottom_pad - text_block_h

    # Safe vertical zone for the product photo: strictly between header and text block
    header_bottom = header_top + max(badge_h, int(h * 0.085)) + int(min(w, h) * 0.02)
    safe_bottom = text_block_top - int(min(w, h) * 0.03)
    safe_height = max(120, safe_bottom - header_bottom)

    if show_product_overlay and product_image_path and product_image_path.exists():
        with Image.open(product_image_path) as prod:
            prod_rgba = prod.convert("RGBA")
            max_w = int(inner_w * 0.56)
            max_h = min(int(h * 0.42), safe_height)
            prod_rgba.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            target_x = int(w * product_offset_x - prod_rgba.width / 2)
            target_y = int(h * product_offset_y - prod_rgba.height / 2)
            min_x = inner_left + pad_x
            max_x = max(min_x, inner_right - pad_x - prod_rgba.width)
            min_y = header_bottom
            max_y = max(min_y, safe_bottom - prod_rgba.height)
            px = max(min_x, min(max_x, target_x))
            py = max(min_y, min(max_y, target_y))
            canvas.alpha_composite(prod_rgba, (px, py))

    # Draw real text layers (never overlapping)
    text_x = inner_left + pad_x
    cursor_y = text_block_top

    if has_bg:
        # Soft accent divider line above headline
        draw.line([(text_x, cursor_y - 12), (text_x + int(w * 0.1), cursor_y - 12)], fill=accent, width=4)

    draw.multiline_text((text_x, cursor_y), wrapped_headline, fill=text_color, font=title_font, spacing=8)
    cursor_y += hl_h + gap_sm

    if wrapped_sub:
        draw.multiline_text((text_x, cursor_y), wrapped_sub, fill=sub_color, font=sub_font, spacing=4)
        cursor_y += sub_h + gap_md
    else:
        cursor_y += gap_md - gap_sm

    draw.rounded_rectangle([text_x, cursor_y, text_x + cta_w, cursor_y + cta_h], radius=12, fill=accent)
    draw.text(
        (text_x + (cta_w - (cta_bbox[2] - cta_bbox[0])) // 2, cursor_y + (cta_h - (cta_bbox[3] - cta_bbox[1])) // 2 - 2),
        cta_label,
        fill=cta_text_color,
        font=cta_font,
    )

    if qr_image_path and qr_image_path.exists():
        with Image.open(qr_image_path) as qr_img:
            qr_rgba = qr_img.convert("RGBA")
            clamped_pct = max(0.08, min(0.28, float(qr_size_pct)))
            target_qr_px = max(96, int(min(w, h) * clamped_pct))
            qr_rgba = qr_rgba.resize((target_qr_px, target_qr_px), Image.Resampling.NEAREST)
            qx = int(w * qr_offset_x - target_qr_px / 2)
            qy = int(h * qr_offset_y - target_qr_px / 2)
            qx = max(inner_left + pad_x, min(inner_right - pad_x - target_qr_px, qx))
            qy = max(header_top, min(inner_bottom - bottom_pad - target_qr_px, qy))
            canvas.alpha_composite(qr_rgba, (qx, qy))

    out = io.BytesIO()
    canvas.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()
