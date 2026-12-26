from pathlib import Path
from typing import Dict, List, Optional, Tuple

from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user, parse_object_id, rate_limit
from app.core.database import get_db
from app.core.errors import AppError
from app.services.calendar_service import export_calendar_csv, export_calendar_ics
from app.services.report_service import build_campaign_pdf, build_campaign_zip

router = APIRouter(prefix="/export", tags=["export"], dependencies=[Depends(rate_limit)])


async def _find_campaign_assets(
    db: AsyncDatabase, campaign: dict
) -> Tuple[Optional[Path], Optional[Path], List[Dict[str, str]]]:
    asset_ids = list(campaign.get("brief", {}).get("asset_ids", []))
    seen_ids = set()
    product_path: Optional[Path] = None
    logo_path: Optional[Path] = None
    campaign_assets: List[Dict[str, str]] = []
    for aid in asset_ids:
        if not ObjectId.is_valid(aid) or aid in seen_ids:
            continue
        asset = await db["assets"].find_one({"_id": ObjectId(aid), "user_id": campaign["user_id"]})
        if not asset:
            continue
        seen_ids.add(str(asset["_id"]))
        p = Path(asset["storage_path"])
        campaign_assets.append(
            {
                "id": str(asset["_id"]),
                "kind": asset["kind"],
                "original_filename": asset.get("original_filename", "asset"),
                "storage_path": str(p),
            }
        )
        if asset["kind"] == "product_photo" and product_path is None:
            product_path = p
        elif asset["kind"] == "logo" and logo_path is None:
            logo_path = p

    # Include AI-generated background/visual assets linked to this campaign
    ai_docs = (
        await db["assets"]
        .find({"campaign_id": campaign["_id"], "user_id": campaign["user_id"], "kind": "ai_bg"})
        .limit(30)
        .to_list(length=30)
    )
    for asset in ai_docs:
        aid = str(asset["_id"])
        if aid in seen_ids:
            continue
        seen_ids.add(aid)
        campaign_assets.append(
            {
                "id": aid,
                "kind": asset["kind"],
                "original_filename": asset.get("original_filename", "ai-poster.png"),
                "storage_path": str(Path(asset["storage_path"])),
            }
        )
    return product_path, logo_path, campaign_assets


@router.get("/campaigns/{campaign_id}/calendar.csv")
async def download_calendar_csv(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> Response:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    events = campaign.get("outputs", {}).get("calendar_events", [])
    data = export_calendar_csv(events)
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="calendar-{campaign_id}.csv"'},
    )


@router.get("/campaigns/{campaign_id}/calendar.ics")
async def download_calendar_ics(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> Response:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    events = campaign.get("outputs", {}).get("calendar_events", [])
    data = export_calendar_ics(events, campaign.get("title", "Atelier"))
    return Response(
        content=data,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="calendar-{campaign_id}.ics"'},
    )


@router.get("/campaigns/{campaign_id}/report.pdf")
async def download_report_pdf(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> Response:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    pdf_bytes = build_campaign_pdf(campaign)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="atelier-report-{campaign_id}.pdf"'},
    )


@router.get("/campaigns/{campaign_id}/bundle.zip")
async def download_bundle_zip(
    campaign_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> Response:
    c_oid = parse_object_id(campaign_id, "campaign_id")
    campaign = await db["campaigns"].find_one({"_id": c_oid, "user_id": current_user["_id"]})
    if not campaign:
        raise AppError("NOT_FOUND", "Campaign not found", status_code=404)
    product_path, logo_path, campaign_assets = await _find_campaign_assets(db, campaign)
    zip_bytes = build_campaign_zip(campaign, product_path, logo_path, campaign_assets)
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="atelier-bundle-{campaign_id}.zip"'},
    )
