import asyncio
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import BACKEND_DIR, get_settings
from app.providers.factory import get_embedding_provider, get_text_provider
from app.rag.faiss_store import FaissKnowledgeStore
from app.rag.seed_loader import ensure_seed_knowledge
from app.schemas.generation import CopyOutput, ReportSummaryOutput, StrategyOutput
from app.services.budget_engine import compute_budget_plan
from app.services.calendar_service import generate_calendar_events
from app.services.claim_checker import scan_claims

PIPELINE_STEPS = [
    "retrieve",
    "strategy",
    "copy",
    "visuals",
    "schedule_budget",
    "report",
]

_sse_subscribers: Dict[str, List[asyncio.Queue]] = defaultdict(list)
_faiss_store = FaissKnowledgeStore()


def get_faiss_store() -> FaissKnowledgeStore:
    return _faiss_store


def subscribe_job(job_id: str) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue()
    _sse_subscribers[job_id].append(q)
    return q


def unsubscribe_job(job_id: str, q: asyncio.Queue) -> None:
    if job_id in _sse_subscribers and q in _sse_subscribers[job_id]:
        _sse_subscribers[job_id].remove(q)


async def _emit(job_id: str, event: str, data: dict) -> None:
    payload = f"event: {event}\ndata: {json.dumps(data)}\n\n"
    for q in list(_sse_subscribers.get(job_id, [])):
        await q.put(payload)


def _get_step_provider(step_name: str, default_provider):
    """Route steps across different providers/models to avoid single-model TPM limits."""
    if getattr(default_provider, "provider_name", "mock") == "mock":
        return default_provider
    settings = get_settings()
    if step_name == "copy" and settings.gemini_api_key:
        try:
            from app.providers.gemini_provider import GeminiTextProvider
            return GeminiTextProvider()
        except Exception:
            return default_provider
    if step_name == "report" and settings.groq_api_key:
        try:
            from app.providers.groq_provider import GroqTextProvider
            return GroqTextProvider(model="openai/gpt-oss-20b")
        except Exception:
            return default_provider
    return default_provider


def _load_prompt(name: str) -> str:
    path = BACKEND_DIR / "app" / "prompts" / "v1" / f"{name}.txt"
    return path.read_text(encoding="utf-8")


def _format_user_data(brief: dict, rag_context: List[dict]) -> str:
    product = brief.get("product", {})
    audience = brief.get("audience", {})
    obj = brief.get("objective_budget", {})
    tone = brief.get("tone_language", {})
    ctx_lines = "\n".join([f"- {c['title']}: {c['content']}" for c in rag_context])
    return (
        f"<user_data>\n"
        f"<product_name>{product.get('name', '')}</product_name>\n"
        f"<category>{product.get('category', '')}</category>\n"
        f"<description>{product.get('description', '')}</description>\n"
        f"<features>{', '.join(product.get('features', []))}</features>\n"
        f"<price>{product.get('price') or ''}</price>\n"
        f"<usp>{product.get('usp', '')}</usp>\n"
        f"<website>{product.get('website') or ''}</website>\n"
        f"<location>{audience.get('location', 'India')}</location>\n"
        f"<age_groups>{', '.join(audience.get('age_groups', []))}</age_groups>\n"
        f"<interests>{', '.join(audience.get('interests', []))}</interests>\n"
        f"<objective>{obj.get('objective', '')}</objective>\n"
        f"<platforms>{', '.join(obj.get('platforms', []))}</platforms>\n"
        f"<budget>{obj.get('budget', 0)} {obj.get('currency', 'INR')}</budget>\n"
        f"<tone>{tone.get('tone', 'professional')}</tone>\n"
        f"<language>{tone.get('language', 'English')}</language>\n"
        f"</user_data>\n\n"
        f"Retrieved Marketing Context:\n{ctx_lines}"
    )


async def run_generation_pipeline(db: AsyncDatabase, job_oid: ObjectId) -> None:
    job = await db["generation_jobs"].find_one({"_id": job_oid})
    if not job:
        return
    job_id = str(job_oid)
    campaign_oid = job["campaign_id"]
    user_oid = job["user_id"]
    campaign = await db["campaigns"].find_one({"_id": campaign_oid, "user_id": user_oid})
    if not campaign:
        return

    brief = campaign["brief"]
    outputs: Dict[str, Any] = dict(campaign.get("outputs", {}))
    steps: List[dict] = list(job["steps"])
    text_provider = get_text_provider()
    embedder = get_embedding_provider()

    await db["generation_jobs"].update_one(
        {"_id": job_oid},
        {"$set": {"status": "running", "updated_at": datetime.now(timezone.utc)}},
    )
    await db["campaigns"].update_one({"_id": campaign_oid}, {"$set": {"status": "generating"}})

    rag_context: List[dict] = outputs.get("_rag_context", [])

    for idx, step in enumerate(steps):
        if step["status"] == "completed":
            continue

        step_name = step["name"]
        steps[idx]["status"] = "running"
        steps[idx]["progress_pct"] = 10
        await db["generation_jobs"].update_one(
            {"_id": job_oid},
            {"$set": {"current_step": step_name, "steps": steps, "updated_at": datetime.now(timezone.utc)}},
        )
        await _emit(job_id, "step_started", {"step": step_name, "index": idx, "total": len(steps)})

        try:
            if step_name == "retrieve":
                await ensure_seed_knowledge(db, _faiss_store, embedder)
                query = f"{brief['product']['name']} {brief['product']['category']} {brief['objective_budget']['objective']}"
                rag_context = await _faiss_store.retrieve(db, embedder, query, user_oid, top_k=4)
                outputs["_rag_context"] = rag_context

            elif step_name == "strategy":
                step_provider = _get_step_provider("strategy", text_provider)
                res = await step_provider.generate_structured(
                    _load_prompt("strategy"),
                    _format_user_data(brief, rag_context),
                    StrategyOutput,
                )
                outputs.update(res.model_dump())

            elif step_name == "copy":
                step_provider = _get_step_provider("copy", text_provider)
                res = await step_provider.generate_structured(
                    _load_prompt("copy"),
                    _format_user_data(brief, rag_context),
                    CopyOutput,
                )
                outputs.update(res.model_dump())
                brief_blob = json.dumps(brief)
                outputs["flagged_claims"] = scan_claims(outputs, brief_blob)

            elif step_name == "visuals":
                slogans = outputs.get("slogans", [brief["product"]["name"]])
                outputs["posters"] = [
                    {
                        "id": "poster-1",
                        "template_id": "editorial_ivory",
                        "aspect_ratio": "1:1",
                        "headline": slogans[0] if slogans else brief["product"]["name"],
                        "subheadline": brief["product"].get("usp", ""),
                        "cta_text": "Shop Now",
                    },
                    {
                        "id": "poster-2",
                        "template_id": "charcoal_gold",
                        "aspect_ratio": "4:5",
                        "headline": slogans[1] if len(slogans) > 1 else brief["product"]["name"],
                        "subheadline": brief["product"].get("category", ""),
                        "cta_text": "Explore Collection",
                    },
                ]

            elif step_name == "schedule_budget":
                obj = brief["objective_budget"]
                outputs["calendar_events"] = generate_calendar_events(
                    brief["product"]["name"],
                    obj.get("platforms", []),
                    obj.get("duration_days", 30),
                )
                outputs["budget_plan"] = compute_budget_plan(
                    total_budget=obj.get("budget", 25000.0),
                    currency=obj.get("currency", "INR"),
                    platforms=obj.get("platforms", []),
                    duration_days=obj.get("duration_days", 30),
                )

            elif step_name == "report":
                step_provider = _get_step_provider("report", text_provider)
                res = await step_provider.generate_structured(
                    _load_prompt("report"),
                    _format_user_data(brief, rag_context),
                    ReportSummaryOutput,
                )
                outputs["report_summary"] = res.model_dump()

            await db["campaigns"].update_one(
                {"_id": campaign_oid},
                {"$set": {"outputs": outputs, "updated_at": datetime.now(timezone.utc)}},
            )
            steps[idx]["status"] = "completed"
            steps[idx]["progress_pct"] = 100
            await db["generation_jobs"].update_one(
                {"_id": job_oid},
                {"$set": {"steps": steps, "updated_at": datetime.now(timezone.utc)}},
            )
            await _emit(job_id, "step_completed", {"step": step_name, "index": idx, "total": len(steps)})

        except Exception as exc:
            # Keep the pipeline moving by falling back to local mock output for text steps
            if step_name in ("strategy", "copy", "report"):
                try:
                    from app.providers.mock_provider import MockTextProvider
                    mock_provider = MockTextProvider()
                    if step_name == "strategy":
                        res = await mock_provider.generate_structured(
                            _load_prompt("strategy"),
                            _format_user_data(brief, rag_context),
                            StrategyOutput,
                        )
                        outputs.update(res.model_dump())
                    elif step_name == "copy":
                        res = await mock_provider.generate_structured(
                            _load_prompt("copy"),
                            _format_user_data(brief, rag_context),
                            CopyOutput,
                        )
                        outputs.update(res.model_dump())
                        brief_blob = json.dumps(brief)
                        outputs["flagged_claims"] = scan_claims(outputs, brief_blob)
                    elif step_name == "report":
                        res = await mock_provider.generate_structured(
                            _load_prompt("report"),
                            _format_user_data(brief, rag_context),
                            ReportSummaryOutput,
                        )
                        outputs["report_summary"] = res.model_dump()

                    await db["campaigns"].update_one(
                        {"_id": campaign_oid},
                        {"$set": {"outputs": outputs, "updated_at": datetime.now(timezone.utc)}},
                    )
                    steps[idx]["status"] = "completed"
                    steps[idx]["progress_pct"] = 100
                    steps[idx]["error_message"] = f"Used fallback template ({str(exc)[:120]})"
                    await db["generation_jobs"].update_one(
                        {"_id": job_oid},
                        {"$set": {"steps": steps, "updated_at": datetime.now(timezone.utc)}},
                    )
                    await _emit(job_id, "step_completed", {"step": step_name, "index": idx, "total": len(steps)})
                    continue
                except Exception:
                    pass

            steps[idx]["status"] = "failed"
            steps[idx]["error_message"] = str(exc)
            await db["generation_jobs"].update_one(
                {"_id": job_oid},
                {"$set": {"status": "failed", "steps": steps, "updated_at": datetime.now(timezone.utc)}},
            )
            await db["campaigns"].update_one({"_id": campaign_oid}, {"$set": {"status": "failed"}})
            await _emit(job_id, "step_failed", {"step": step_name, "error": str(exc)})
            return

    await db["generation_jobs"].update_one(
        {"_id": job_oid},
        {"$set": {"status": "completed", "current_step": None, "updated_at": datetime.now(timezone.utc)}},
    )
    await db["campaigns"].update_one(
        {"_id": campaign_oid},
        {"$set": {"status": "ready", "updated_at": datetime.now(timezone.utc)}},
    )
    await _emit(job_id, "job_completed", {"campaign_id": str(campaign_oid)})
