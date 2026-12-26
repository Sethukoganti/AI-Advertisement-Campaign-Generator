from datetime import datetime, timezone
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from pymongo import DESCENDING
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.database import get_db
from app.core.errors import AppError
from app.providers.factory import get_text_provider
from app.services.ab_testing_service import (
    analyze_ab_experiment,
    compute_variant_kpis,
    parse_performance_csv,
    two_proportion_z_test,
)

router = APIRouter(prefix="/experiments", tags=["experiments"], dependencies=[Depends(rate_limit)])


class VariantInput(BaseModel):
    headline: str = Field(..., min_length=1, max_length=240)
    description: str = Field(default="", max_length=1000)
    cta: str = Field(default="Shop Now", max_length=80)
    poster_template: Optional[str] = None


class ExperimentCreateRequest(BaseModel):
    campaign_id: Optional[str] = None
    name: str = Field(..., min_length=1, max_length=180)
    platform: str = "Instagram"
    target_audience: str = "Primary audience"
    duration_days: int = Field(default=14, ge=1, le=180)
    budget_a: float = Field(default=5000.0, ge=0)
    budget_b: float = Field(default=5000.0, ge=0)
    variant_a: VariantInput
    variant_b: VariantInput


class ExperimentMetricRequest(BaseModel):
    variant: Literal["A", "B"]
    impressions: int = Field(default=0, ge=0)
    reach: int = Field(default=0, ge=0)
    clicks: int = Field(default=0, ge=0)
    conversions: int = Field(default=0, ge=0)
    engagements: int = Field(default=0, ge=0)
    spend: float = Field(default=0.0, ge=0)
    revenue: float = Field(default=0.0, ge=0)
    data_source: Literal["recorded", "estimated"] = "recorded"


class CsvImportRequest(BaseModel):
    csv_text: str = Field(..., min_length=5, max_length=200000)


async def _aggregate_experiment_metrics(db: AsyncDatabase, experiment_oid) -> tuple[dict, dict, dict, dict]:
    records = await db["performance_records"].find({"experiment_id": experiment_oid}).to_list(length=1000)
    totals = {
        "A": {"impressions": 0, "reach": 0, "clicks": 0, "conversions": 0, "engagements": 0, "spend": 0.0, "revenue": 0.0},
        "B": {"impressions": 0, "reach": 0, "clicks": 0, "conversions": 0, "engagements": 0, "spend": 0.0, "revenue": 0.0},
    }
    for r in records:
        v = r.get("variant")
        if v in totals:
            for k in ("impressions", "reach", "clicks", "conversions", "engagements"):
                totals[v][k] += int(r.get(k, 0))
            for k in ("spend", "revenue"):
                totals[v][k] += float(r.get(k, 0.0))

    kpis_a = compute_variant_kpis(**totals["A"])
    kpis_b = compute_variant_kpis(**totals["B"])
    ctr_test = two_proportion_z_test(kpis_a["clicks"], kpis_a["impressions"], kpis_b["clicks"], kpis_b["impressions"])
    conv_test = two_proportion_z_test(kpis_a["conversions"], kpis_a["clicks"], kpis_b["conversions"], kpis_b["clicks"])
    return kpis_a, kpis_b, ctr_test, conv_test


@router.post("/", status_code=201)
async def create_experiment(
    payload: ExperimentCreateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    campaign_oid = None
    if payload.campaign_id:
        campaign_oid = parse_object_id(payload.campaign_id, "campaign_id")
        camp = await db["campaigns"].find_one({"_id": campaign_oid, "user_id": current_user["_id"]})
        if not camp:
            raise AppError("NOT_FOUND", "Campaign not found", status_code=404)

    now = datetime.now(timezone.utc)
    exp_doc = {
        "user_id": current_user["_id"],
        "campaign_id": campaign_oid,
        "name": payload.name.strip(),
        "platform": payload.platform,
        "target_audience": payload.target_audience,
        "duration_days": payload.duration_days,
        "budget_a": payload.budget_a,
        "budget_b": payload.budget_b,
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    res = await db["ab_experiments"].insert_one(exp_doc)
    exp_oid = res.inserted_id

    for label, v in (("A", payload.variant_a), ("B", payload.variant_b)):
        await db["ab_variants"].insert_one(
            {
                "experiment_id": exp_oid,
                "user_id": current_user["_id"],
                "label": label,
                **v.model_dump(),
                "created_at": now,
            }
        )

    return await get_experiment(str(exp_oid), current_user=current_user, db=db)


@router.get("/")
async def list_experiments(
    campaign_id: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> List[dict]:
    query: dict = {"user_id": current_user["_id"]}
    if campaign_id:
        query["campaign_id"] = parse_object_id(campaign_id, "campaign_id")
    docs = await db["ab_experiments"].find(query).sort("created_at", DESCENDING).limit(50).to_list(length=50)
    out = []
    for d in docs:
        kpis_a, kpis_b, ctr_test, conv_test = await _aggregate_experiment_metrics(db, d["_id"])
        variants = await db["ab_variants"].find({"experiment_id": d["_id"]}).to_list(length=5)
        out.append(
            {
                "id": str(d["_id"]),
                "campaign_id": str(d["campaign_id"]) if d.get("campaign_id") else None,
                "name": d["name"],
                "platform": d["platform"],
                "target_audience": d["target_audience"],
                "duration_days": d["duration_days"],
                "budget_a": d["budget_a"],
                "budget_b": d["budget_b"],
                "variants": {v["label"]: {k: val for k, val in v.items() if k not in ("_id", "experiment_id", "user_id")} for v in variants},
                "kpis": {"A": kpis_a, "B": kpis_b},
                "significance": {"ctr": ctr_test, "conversion": conv_test},
                "analysis": d.get("analysis"),
                "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
            }
        )
    return out


@router.get("/{experiment_id}")
async def get_experiment(
    experiment_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    e_oid = parse_object_id(experiment_id, "experiment_id")
    d = await db["ab_experiments"].find_one({"_id": e_oid, "user_id": current_user["_id"]})
    if not d:
        raise AppError("NOT_FOUND", "Experiment not found", status_code=404)
    kpis_a, kpis_b, ctr_test, conv_test = await _aggregate_experiment_metrics(db, e_oid)
    variants = await db["ab_variants"].find({"experiment_id": e_oid}).to_list(length=5)
    return {
        "id": str(d["_id"]),
        "campaign_id": str(d["campaign_id"]) if d.get("campaign_id") else None,
        "name": d["name"],
        "platform": d["platform"],
        "target_audience": d["target_audience"],
        "duration_days": d["duration_days"],
        "budget_a": d["budget_a"],
        "budget_b": d["budget_b"],
        "variants": {v["label"]: {k: val for k, val in v.items() if k not in ("_id", "experiment_id", "user_id")} for v in variants},
        "kpis": {"A": kpis_a, "B": kpis_b},
        "significance": {"ctr": ctr_test, "conversion": conv_test},
        "analysis": d.get("analysis"),
        "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
    }


@router.post("/{experiment_id}/metrics", status_code=201)
async def add_experiment_metric(
    experiment_id: str,
    payload: ExperimentMetricRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    e_oid = parse_object_id(experiment_id, "experiment_id")
    exp = await db["ab_experiments"].find_one({"_id": e_oid, "user_id": current_user["_id"]})
    if not exp:
        raise AppError("NOT_FOUND", "Experiment not found", status_code=404)
    now = datetime.now(timezone.utc)
    await db["performance_records"].insert_one(
        {
            "experiment_id": e_oid,
            "user_id": current_user["_id"],
            **payload.model_dump(),
            "recorded_at": now,
        }
    )
    return await get_experiment(experiment_id, current_user=current_user, db=db)


@router.post("/{experiment_id}/metrics/import-csv", status_code=201)
async def import_experiment_csv(
    experiment_id: str,
    payload: CsvImportRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    e_oid = parse_object_id(experiment_id, "experiment_id")
    exp = await db["ab_experiments"].find_one({"_id": e_oid, "user_id": current_user["_id"]})
    if not exp:
        raise AppError("NOT_FOUND", "Experiment not found", status_code=404)

    rows = parse_performance_csv(payload.csv_text)
    now = datetime.now(timezone.utc)
    for row in rows:
        await db["performance_records"].insert_one(
            {
                "experiment_id": e_oid,
                "user_id": current_user["_id"],
                **row,
                "recorded_at": now,
            }
        )
    return await get_experiment(experiment_id, current_user=current_user, db=db)


@router.post("/{experiment_id}/analyze")
async def analyze_experiment_endpoint(
    experiment_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> dict:
    e_oid = parse_object_id(experiment_id, "experiment_id")
    exp = await db["ab_experiments"].find_one({"_id": e_oid, "user_id": current_user["_id"]})
    if not exp:
        raise AppError("NOT_FOUND", "Experiment not found", status_code=404)

    kpis_a, kpis_b, ctr_test, conv_test = await _aggregate_experiment_metrics(db, e_oid)
    provider = get_text_provider()
    analysis = await analyze_ab_experiment(
        provider,
        experiment=exp,
        kpis_a=kpis_a,
        kpis_b=kpis_b,
        ctr_test=ctr_test,
        conv_test=conv_test,
    )
    analysis_dict = {
        **analysis.model_dump(),
        "provider": provider.provider_name,
        "is_mock": provider.provider_name == "mock",
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
    }
    await db["ab_experiments"].update_one({"_id": e_oid}, {"$set": {"analysis": analysis_dict}})
    return await get_experiment(experiment_id, current_user=current_user, db=db)

