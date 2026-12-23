from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.database import get_db
from app.core.errors import AppError
from app.providers.factory import get_embedding_provider
from app.schemas.campaign import (
    CampaignBrief,
    CampaignCreateRequest,
    CampaignResponse,
    CampaignUpdateRequest,
)
from app.services.budget_engine import compute_budget_plan
from app.workers.pipeline_runner import get_faiss_store

router = APIRouter(prefix="/campaigns", tags=["campaigns"], dependencies=[Depends(rate_limit)])


def _to_campaign_response(doc: dict) -> CampaignResponse:
    return CampaignResponse(
        id=str(doc["_id"]),
        user_id=str(doc["user_id"]),
        title=doc["title"],
        status=doc["status"],
        is_demo=doc.get("is_demo", False),
        brief=CampaignBrief(**doc["brief"]),
        outputs=doc.get("outputs", {}),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


@router.get("/", response_model=List[CampaignResponse])
async def list_campaigns(
    q: Optional[str] = Query(default=None, max_length=100),
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[CampaignResponse]:
    query: dict = {"user_id": current_user["_id"]}
    if q and q.strip():
        query["title"] = {"$regex": q.strip(), "$options": "i"}
    cursor = db["campaigns"].find(query).sort("updated_at", DESCENDING).limit(100)
    docs = await cursor.to_list(length=100)
    return [_to_campaign_response(d) for d in docs]


@router.post("/", response_model=CampaignResponse, status_code=201)
async def create_campaign(
    payload: CampaignCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> CampaignResponse:
    now = datetime.now(timezone.utc)
    title = (payload.title or payload.brief.product.name).strip()
    doc = {
        "user_id": current_user["_id"],
        "title": title,
        "status": "draft",
        "is_demo": False,
        "brief": payload.brief.model_dump(),
        "outputs": {},
        "created_at": now,
        "updated_at": now,
    }
    res = await db["campaigns"].insert_one(doc)
    doc["_id"] = res.inserted_id
    return _to_campaign_response(doc)


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> CampaignResponse:
    oid = parse_object_id(campaign_id, "campaign_id")
    doc = await db["campaigns"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not doc:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    return _to_campaign_response(doc)


@router.patch("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: str,
    payload: CampaignUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> CampaignResponse:
    oid = parse_object_id(campaign_id, "campaign_id")
    existing = await db["campaigns"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not existing:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    updates: dict = {"updated_at": datetime.now(timezone.utc)}
    if payload.title is not None:
        updates["title"] = payload.title.strip()
    if payload.brief is not None:
        updates["brief"] = payload.brief.model_dump()
    if payload.outputs is not None:
        updates["outputs"] = payload.outputs

    await db["campaigns"].update_one({"_id": oid, "user_id": current_user["_id"]}, {"$set": updates})
    if payload.outputs is not None:
        last_ver = (
            await db["content_versions"]
            .find({"campaign_id": oid, "section": "outputs", "item_id": "all"})
            .sort("version_number", DESCENDING)
            .limit(1)
            .to_list(length=1)
        )
        next_ver = (last_ver[0]["version_number"] + 1) if last_ver else 1
        await db["content_versions"].insert_one(
            {
                "user_id": current_user["_id"],
                "campaign_id": oid,
                "section": "outputs",
                "item_id": "all",
                "version_number": next_ver,
                "data": existing.get("outputs", {}),
                "source": "user_edit",
                "created_at": datetime.now(timezone.utc),
            }
        )
    updated = await db["campaigns"].find_one({"_id": oid})
    return _to_campaign_response(updated)


@router.post("/{campaign_id}/duplicate", response_model=CampaignResponse, status_code=201)
async def duplicate_campaign(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> CampaignResponse:
    oid = parse_object_id(campaign_id, "campaign_id")
    existing = await db["campaigns"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not existing:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    now = datetime.now(timezone.utc)
    copy_doc = {
        "user_id": current_user["_id"],
        "title": f"{existing['title']} (Copy)",
        "status": existing["status"],
        "is_demo": False,
        "brief": existing["brief"],
        "outputs": existing.get("outputs", {}),
        "created_at": now,
        "updated_at": now,
    }
    res = await db["campaigns"].insert_one(copy_doc)
    copy_doc["_id"] = res.inserted_id
    return _to_campaign_response(copy_doc)


@router.delete("/{campaign_id}", status_code=204)
async def delete_campaign(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> None:
    oid = parse_object_id(campaign_id, "campaign_id")
    res = await db["campaigns"].delete_one({"_id": oid, "user_id": current_user["_id"]})
    if res.deleted_count == 0:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    await db["content_versions"].delete_many({"campaign_id": oid, "user_id": current_user["_id"]})


class BudgetRecalcRequest(BaseModel):
    weights: Dict[str, float]


@router.post("/{campaign_id}/budget/recalculate")
async def recalculate_budget(
    campaign_id: str,
    payload: BudgetRecalcRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    obj = campaign["brief"]["objective_budget"]
    plan = compute_budget_plan(
        total_budget=obj.get("budget", 25000.0),
        currency=obj.get("currency", "INR"),
        platforms=obj.get("platforms", []),
        duration_days=obj.get("duration_days", 30),
        custom_weights=payload.weights,
    )
    outputs = dict(campaign.get("outputs", {}))
    outputs["budget_plan"] = plan
    await db["campaigns"].update_one(
        {"_id": oid},
        {"$set": {"outputs": outputs, "updated_at": datetime.now(timezone.utc)}},
    )
    return plan


@router.get("/{campaign_id}/versions/{section}/{item_id}")
async def list_versions(
    campaign_id: str,
    section: str,
    item_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[dict]:
    oid = parse_object_id(campaign_id, "campaign_id")
    docs = (
        await db["content_versions"]
        .find({"campaign_id": oid, "user_id": current_user["_id"], "section": section, "item_id": item_id})
        .sort("version_number", DESCENDING)
        .limit(20)
        .to_list(length=20)
    )
    return [
        {
            "version_number": d["version_number"],
            "source": d["source"],
            "created_at": d["created_at"],
            "data": d["data"],
        }
        for d in docs
    ]


class RestoreRequest(BaseModel):
    version_number: int


@router.post("/{campaign_id}/versions/{section}/{item_id}/restore", response_model=CampaignResponse)
async def restore_version(
    campaign_id: str,
    section: str,
    item_id: str,
    payload: RestoreRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> CampaignResponse:
    oid = parse_object_id(campaign_id, "campaign_id")
    ver = await db["content_versions"].find_one(
        {
            "campaign_id": oid,
            "user_id": current_user["_id"],
            "section": section,
            "item_id": item_id,
            "version_number": payload.version_number,
        }
    )
    if not ver:
        raise AppError("NOT_FOUND", "Version not found", status_code=404)
    await db["campaigns"].update_one(
        {"_id": oid, "user_id": current_user["_id"]},
        {"$set": {"outputs": ver["data"], "updated_at": datetime.now(timezone.utc)}},
    )
    updated = await db["campaigns"].find_one({"_id": oid})
    return _to_campaign_response(updated)


class FavoriteRequest(BaseModel):
    text: str


@router.post("/{campaign_id}/favorites")
async def save_favorite_copy(
    campaign_id: str,
    payload: FavoriteRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    outputs = dict(campaign.get("outputs", {}))
    favs = list(outputs.get("favorite_slogans", []))
    if payload.text not in favs:
        favs.append(payload.text)
    outputs["favorite_slogans"] = favs
    await db["campaigns"].update_one(
        {"_id": oid},
        {"$set": {"outputs": outputs, "updated_at": datetime.now(timezone.utc)}},
    )

    await get_faiss_store().add_chunk(
        db,
        get_embedding_provider(),
        user_id=current_user["_id"],
        scope="user",
        source_type="favorite_copy",
        title=f"Favorite copy for {campaign['title']}",
        content=payload.text,
    )
    return {"favorite_slogans": favs}
