from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


ToneType = Literal["professional", "emotional", "humorous", "persuasive"]


class ProductBrief(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=5, max_length=2000)
    features: List[str] = Field(default_factory=list, max_length=15)
    price: Optional[str] = Field(default=None, max_length=60)
    usp: str = Field(default="", max_length=400)
    website: Optional[str] = Field(default=None, max_length=200)


class AudienceBrief(BaseModel):
    age_groups: List[str] = Field(default_factory=list, max_length=10)
    interests: List[str] = Field(default_factory=list, max_length=20)
    customer_categories: List[str] = Field(default_factory=list, max_length=15)
    location: str = Field(default="India", max_length=120)


class ObjectiveBudgetBrief(BaseModel):
    objective: str = Field(default="Brand Awareness", max_length=100)
    platforms: List[str] = Field(default_factory=lambda: ["Instagram", "Facebook"])
    duration_days: int = Field(default=30, ge=7, le=365)
    budget: float = Field(default=25000.0, ge=0.0, le=100000000.0)
    currency: str = Field(default="INR", max_length=8)


class ToneLanguageBrief(BaseModel):
    tone: ToneType = "professional"
    language: str = Field(default="English", max_length=40)


class CampaignBrief(BaseModel):
    product: ProductBrief
    audience: AudienceBrief = Field(default_factory=AudienceBrief)
    objective_budget: ObjectiveBudgetBrief = Field(default_factory=ObjectiveBudgetBrief)
    tone_language: ToneLanguageBrief = Field(default_factory=ToneLanguageBrief)
    asset_ids: List[str] = Field(default_factory=list)
    brand_kit_id: Optional[str] = None


class CampaignCreateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=140)
    brief: CampaignBrief


class CampaignUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=140)
    brief: Optional[CampaignBrief] = None
    outputs: Optional[Dict[str, Any]] = None


class CampaignResponse(BaseModel):
    id: str
    user_id: str
    title: str
    status: Literal["draft", "generating", "ready", "failed"]
    is_demo: bool = False
    brief: CampaignBrief
    outputs: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
