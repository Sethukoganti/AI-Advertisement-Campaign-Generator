from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, model_validator


class PerformanceMetricCreate(BaseModel):
    platform: str = Field(min_length=1, max_length=50)
    variant: str = Field(default="Control", min_length=1, max_length=60)
    recorded_on: date
    spend: float = Field(default=0, ge=0, le=1_000_000_000)
    impressions: int = Field(default=0, ge=0, le=10_000_000_000)
    clicks: int = Field(default=0, ge=0, le=10_000_000_000)
    conversions: int = Field(default=0, ge=0, le=10_000_000_000)
    revenue: float = Field(default=0, ge=0, le=1_000_000_000)

    @model_validator(mode="after")
    def clicks_cannot_exceed_impressions(self) -> "PerformanceMetricCreate":
        if self.clicks > self.impressions:
            raise ValueError("Clicks cannot exceed impressions")
        return self


class PerformanceMetricResponse(PerformanceMetricCreate):
    id: str
    ctr: Optional[float] = None
    conversion_rate: Optional[float] = None
    roas: Optional[float] = None
