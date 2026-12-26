from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel


class AssetResponse(BaseModel):
    id: str
    user_id: str
    campaign_id: Optional[str] = None
    kind: Literal[
        "product_photo",
        "logo",
        "poster_export",
        "ai_bg",
        "bg_removed",
        "qr_code",
        "voiceover",
    ]
    original_filename: str
    mime_type: str
    size_bytes: int
    width: int
    height: int
    dominant_colors: List[str]
    url: str
    created_at: datetime
    is_mock: bool = False
    provider: Optional[str] = None
    model: Optional[str] = None
    prompt: Optional[str] = None
    style: Optional[str] = None
    aspect_ratio: Optional[str] = None
    warning: Optional[str] = None
    duration_seconds: Optional[float] = None
