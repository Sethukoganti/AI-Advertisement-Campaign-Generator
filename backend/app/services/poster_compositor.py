import io
import textwrap
from pathlib import Path
from typing import Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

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


def _load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/georgiab.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/NirmalaB.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def render_poster_png(
    *,
    template_id: str,
    aspect_ratio: str,
    headline: str,
    subheadline: str,
    cta_text: str,
    product_image_path: Optional[Path] = None,
    logo_image_path: Optional[Path] = None,
    accent_override: Optional[str] = None,
    product_offset_x: float = 0.5,
    product_offset_y: float = 0.48,
) -> bytes:
    w, h = ASPECT_SIZES.get(aspect_ratio, (1080, 1080))
    tpl = TEMPLATES.get(template_id, TEMPLATES["editorial_ivory"])
    accent = accent_override or tpl["accent"]

    canvas = Image.new("RGBA", (w, h), tpl["bg"])
    draw = ImageDraw.Draw(canvas)

    margin = int(min(w, h) * 0.06)
    draw.rectangle(
        [margin, margin, w - margin, h - margin],
        fill=tpl["card"],
        outline=accent,
        width=3,
    )

    # Add a subtle marketing background treatment so the poster reads as an ad,
    # not a raw product photo on a blank canvas.
    draw.ellipse([int(w * 0.58), int(h * 0.04), int(w * 1.08), int(h * 0.48)], fill=accent)
    draw.ellipse([int(w * 0.66), int(h * 0.10), int(w * 0.98), int(h * 0.34)], fill=tpl["card"])

    # Place real product photo if provided
    if product_image_path and product_image_path.exists():
        with Image.open(product_image_path) as prod:
            prod_rgba = prod.convert("RGBA")
            max_w = int(w * 0.56)
            max_h = int(h * 0.42)
            prod_rgba.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
            px = int(w * product_offset_x - prod_rgba.width / 2)
            py = int(h * product_offset_y - prod_rgba.height / 2)
            canvas.alpha_composite(prod_rgba, (max(margin + 12, px), max(margin + 12, py)))

    # Place real logo if provided
    if logo_image_path and logo_image_path.exists():
        with Image.open(logo_image_path) as logo:
            logo_rgba = logo.convert("RGBA")
            logo_rgba.thumbnail((int(w * 0.14), int(h * 0.1)), Image.Resampling.LANCZOS)
            canvas.alpha_composite(logo_rgba, (margin + 28, margin + 28))

    # Draw real text layers (never AI-garbled text)
    title_font = _load_font(int(min(w, h) * 0.055))
    sub_font = _load_font(int(min(w, h) * 0.028))
    cta_font = _load_font(int(min(w, h) * 0.026))

    wrapped = textwrap.fill(headline, width=22)
    text_y = int(h * 0.72)
    draw.multiline_text((margin + 36, text_y), wrapped, fill=tpl["text"], font=title_font, spacing=8)

    if subheadline:
        draw.text((margin + 36, int(h * 0.84)), subheadline[:70], fill=accent, font=sub_font)

    # Benefit/availability badge and CTA pill give the exported asset a clear
    # conversion hierarchy for feeds and stories.
    badge_font = _load_font(int(min(w, h) * 0.018))
    draw.rounded_rectangle([margin + 36, int(h * 0.67), margin + int(w * 0.29), int(h * 0.715)], radius=12, fill=accent)
    draw.text((margin + 54, int(h * 0.682)), "NOW AVAILABLE", fill=tpl["card"], font=badge_font)

    cta_x1 = margin + 36
    cta_y1 = int(h * 0.885)
    cta_x2 = cta_x1 + int(w * 0.32)
    cta_y2 = cta_y1 + int(h * 0.065)
    draw.rounded_rectangle([cta_x1, cta_y1, cta_x2, cta_y2], radius=12, fill=accent)
    draw.text((cta_x1 + 24, cta_y1 + 14), cta_text[:28], fill=tpl["card"], font=cta_font)

    out = io.BytesIO()
    canvas.convert("RGB").save(out, format="PNG", optimize=True)
    return out.getvalue()
