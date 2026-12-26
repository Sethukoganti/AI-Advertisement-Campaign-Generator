from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.database import get_db
from app.core.errors import AppError
from app.providers.factory import get_text_provider
from app.services.competitor_service import analyze_competitor, fetch_public_website_summary

router = APIRouter(prefix="/competitors", tags=["competitors"], dependencies=[Depends(rate_limit)])


class CompetitorAnalyzeRequest(BaseModel):
    campaign_id: Optional[str] = None
    competitor_name: str = Field(..., min_length=1, max_length=160)
    product_description: str = Field(default="", max_length=3000)
    ad_text: str = Field(default="", max_length=3000)
    marketing_info: str = Field(default="", max_length=3000)
    website_url: Optional[str] = Field(default=None, max_length=500)


@router.post("/analyze", status_code=201)
async def analyze_competitor_endpoint(
    payload: CompetitorAnalyzeRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    own_campaign = None
    campaign_oid = None
    if payload.campaign_id:
        campaign_oid = parse_object_id(payload.campaign_id, "campaign_id")
        own_campaign = await db["campaigns"].find_one({"_id": campaign_oid, "user_id": current_user["_id"]})
        if not own_campaign:
            raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    website_summary = None
    if payload.website_url and payload.website_url.strip():
        website_summary = await fetch_public_website_summary(payload.website_url)

    provider = get_text_provider()
    report = await analyze_competitor(
        provider,
        competitor_name=payload.competitor_name.strip(),
        product_description=payload.product_description.strip(),
        ad_text=payload.ad_text.strip(),
        marketing_info=payload.marketing_info.strip(),
        website_summary=website_summary,
        own_campaign=own_campaign,
    )

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": current_user["_id"],
        "campaign_id": campaign_oid,
        "competitor_name": report.competitor_name,
        "website_url": payload.website_url,
        "provider": provider.provider_name,
        "model": provider.model_name,
        "is_mock": provider.provider_name == "mock",
        "report": report.model_dump(),
        "created_at": now,
    }
    res = await db["competitor_analyses"].insert_one(doc)
    return {
        "id": str(res.inserted_id),
        "campaign_id": payload.campaign_id,
        "competitor_name": report.competitor_name,
        "provider": provider.provider_name,
        "model": provider.model_name,
        "is_mock": provider.provider_name == "mock",
        "report": report.model_dump(),
        "created_at": now.isoformat(),
    }


@router.get("/")
async def list_competitor_analyses(
    campaign_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[dict]:
    query: dict = {"user_id": current_user["_id"]}
    if campaign_id:
        query["campaign_id"] = parse_object_id(campaign_id, "campaign_id")
    docs = (
        await db["competitor_analyses"]
        .find(query)
        .sort("created_at", DESCENDING)
        .limit(30)
        .to_list(length=30)
    )
    return [
        {
            "id": str(d["_id"]),
            "campaign_id": str(d["campaign_id"]) if d.get("campaign_id") else None,
            "competitor_name": d["competitor_name"],
            "provider": d.get("provider"),
            "is_mock": bool(d.get("is_mock", False)),
            "report": d.get("report", {}),
            "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
        }
        for d in docs
    ]


@router.get("/{analysis_id}")
async def get_competitor_analysis(
    analysis_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    a_oid = parse_object_id(analysis_id, "analysis_id")
    doc = await db["competitor_analyses"].find_one({"_id": a_oid, "user_id": current_user["_id"]})
    if not doc:
        raise AppError("NOT_FOUND", "Competitor analysis not found", status_code=404)
    return {
        "id": str(doc["_id"]),
        "campaign_id": str(doc["campaign_id"]) if doc.get("campaign_id") else None,
        "competitor_name": doc["competitor_name"],
        "provider": doc.get("provider"),
        "is_mock": bool(doc.get("is_mock", False)),
        "report": doc.get("report", {}),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
    }

