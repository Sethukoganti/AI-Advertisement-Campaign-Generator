import asyncio
from datetime import datetime, timezone
from typing import List, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.api.v1.assets import generate_and_save_campaign_image
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import decode_access_token
from app.providers.factory import get_text_provider
from app.schemas.asset import AssetResponse
from app.schemas.generation import CopyOutput, GenerationJobResponse, JobStepState, ToneType
from app.workers.pipeline_runner import (
    PIPELINE_STEPS,
    run_generation_pipeline,
    subscribe_job,
    unsubscribe_job,
)

router = APIRouter(prefix="/generate", tags=["generate"], dependencies=[Depends(rate_limit)])


def _to_job_response(doc: dict) -> GenerationJobResponse:
    return GenerationJobResponse(
        id=str(doc["_id"]),
        campaign_id=str(doc["campaign_id"]),
        status=doc["status"],
        current_step=doc.get("current_step"),
        steps=[JobStepState(**s) for s in doc["steps"]],
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


@router.post("/campaigns/{campaign_id}", response_model=GenerationJobResponse, status_code=202)
async def start_campaign_generation(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> GenerationJobResponse:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    active_job = await db["generation_jobs"].find_one(
        {
            "user_id": current_user["_id"],
            "campaign_id": c_oid,
            "status": {"$in": ["queued", "running"]},
        }
    )
    if active_job:
        return _to_job_response(active_job)

    now = datetime.now(timezone.utc)
    job_doc = {
        "user_id": current_user["_id"],
        "campaign_id": c_oid,
        "status": "queued",
        "current_step": PIPELINE_STEPS[0],
        "steps": [{"name": s, "status": "pending", "progress_pct": 0} for s in PIPELINE_STEPS],
        "created_at": now,
        "updated_at": now,
    }
    res = await db["generation_jobs"].insert_one(job_doc)
    job_doc["_id"] = res.inserted_id

    asyncio.create_task(run_generation_pipeline(db, res.inserted_id))
    return _to_job_response(job_doc)


@router.get("/jobs/{job_id}", response_model=GenerationJobResponse)
async def get_job_status(
    job_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> GenerationJobResponse:
    j_oid = parse_object_id(job_id, "job_id")
    job = await db["generation_jobs"].find_one({"_id": j_oid, "user_id": current_user["_id"]})
    if not job:
        raise AppError("NOT_FOUND", "Job not found", status_code=404)
    return _to_job_response(job)


@router.get("/jobs/{job_id}/events")
async def stream_job_events(
    job_id: str,
    token: str = Query(...),
    db: AsyncDatabase = Depends(get_db),
) -> StreamingResponse:
    user_id = decode_access_token(token)
    u_oid = parse_object_id(user_id, "user_id")
    j_oid = parse_object_id(job_id, "job_id")
    job = await db["generation_jobs"].find_one({"_id": j_oid, "user_id": u_oid})
    if not job:
        raise AppError("NOT_FOUND", "Job not found", status_code=404)

    async def event_stream():
        q = subscribe_job(job_id)
        try:
            yield f"event: snapshot\ndata: { _to_job_response(job).model_dump_json() }\n\n"
            if job["status"] in ("completed", "failed"):
                return
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield msg
                    if "job_completed" in msg or "step_failed" in msg:
                        break
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            unsubscribe_job(job_id, q)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/jobs/{job_id}/retry", response_model=GenerationJobResponse)
async def retry_failed_job(
    job_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> GenerationJobResponse:
    j_oid = parse_object_id(job_id, "job_id")
    job = await db["generation_jobs"].find_one({"_id": j_oid, "user_id": current_user["_id"]})
    if not job:
        raise AppError("NOT_FOUND", "Job not found", status_code=404)
    has_failed_step = any(s.get("status") == "failed" for s in job.get("steps", []))
    if job["status"] != "failed" and not has_failed_step:
        raise AppError(
            "INVALID_JOB_STATE",
            "Only failed generation jobs can be retried",
            status_code=409,
        )

    steps = job["steps"]
    for s in steps:
        if s["status"] == "failed":
            s["status"] = "pending"
            s["error_message"] = None
    await db["generation_jobs"].update_one(
        {"_id": j_oid},
        {"$set": {"status": "queued", "steps": steps, "updated_at": datetime.now(timezone.utc)}},
    )
    asyncio.create_task(run_generation_pipeline(db, j_oid))
    updated = await db["generation_jobs"].find_one({"_id": j_oid})
    return _to_job_response(updated)


class CampaignImageGenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    style: str = Field(default="editorial_studio", max_length=60)
    aspect_ratio: Literal["1:1", "4:5", "9:16", "16:9"] = "1:1"
    reference_asset_ids: List[str] = Field(default_factory=list, max_length=3)


@router.post(
    "/campaigns/{campaign_id}/image",
    response_model=AssetResponse,
    status_code=201,
)
async def generate_campaign_image(
    campaign_id: str,
    payload: CampaignImageGenerateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> AssetResponse:
    return await generate_and_save_campaign_image(
        db=db,
        current_user=current_user,
        campaign_id=campaign_id,
        prompt=payload.prompt,
        style=payload.style,
        aspect_ratio=payload.aspect_ratio,
        reference_asset_ids=payload.reference_asset_ids,
    )


class RegenerateItemRequest(BaseModel):
    section: str
    tone: ToneType | None = None


@router.post("/campaigns/{campaign_id}/regenerate-item")
async def regenerate_item(
    campaign_id: str,
    payload: RegenerateItemRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    brief = dict(campaign["brief"])
    if payload.tone:
        brief["tone_language"] = {**brief.get("tone_language", {}), "tone": payload.tone}

    tone = brief.get("tone_language", {}).get("tone", "professional")
    language = brief.get("tone_language", {}).get("language", "English")
    tone_guidance = {
        "professional": "authoritative, refined, editorial, and data-conscious",
        "emotional": "warm, heartfelt, human, and story-driven",
        "humorous": "witty, playful, clever, and lighthearted with memorable wordplay",
        "persuasive": "bold, benefit-led, urgent, and conversion-focused",
    }.get(tone, "clear and engaging")

    provider = get_text_provider()
    product = brief["product"]
    system_msg = (
        f"You are an expert ad copywriter. Rewrite the requested campaign section ('{payload.section}') "
        f"in a distinctly {tone.upper()} tone ({tone_guidance}) in {language}. "
        "Make sure every line clearly reflects the selected tone — do NOT reuse generic neutral copy. "
        "Return strict JSON matching the schema."
    )
    user_msg = (
        f"<product_name>{product['name']}</product_name>\n"
        f"<category>{product['category']}</category>\n"
        f"<usp>{product.get('usp', '')}</usp>\n"
        f"<tone>{tone}</tone>\n"
        f"<language>{language}</language>\n"
        f"<section>{payload.section}</section>"
    )
    fresh = await provider.generate_structured(system_msg, user_msg, CopyOutput)
    fresh_dict = fresh.model_dump()

    outputs = dict(campaign.get("outputs", {}))
    if payload.section in fresh_dict:
        outputs[payload.section] = fresh_dict[payload.section]

    await db["campaigns"].update_one(
        {"_id": c_oid},
        {"$set": {"outputs": outputs, "updated_at": datetime.now(timezone.utc)}},
    )
    return {"section": payload.section, "data": outputs.get(payload.section)}
