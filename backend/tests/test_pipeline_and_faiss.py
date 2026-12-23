from datetime import datetime, timezone

import pytest
from bson import ObjectId

import app.workers.pipeline_runner as pipeline_runner
from app.providers.mock_provider import MockEmbeddingProvider
from app.rag.faiss_store import FaissKnowledgeStore


@pytest.mark.asyncio
async def test_faiss_retrieval_never_returns_another_users_content(fake_db, tmp_path) -> None:
    store = FaissKnowledgeStore(tmp_path / "isolation.index")
    embedder = MockEmbeddingProvider()
    user_a = ObjectId()
    user_b = ObjectId()
    await store.add_chunk(
        fake_db,
        embedder,
        user_id=user_a,
        scope="user",
        source_type="brand_voice",
        title="A voice",
        content="quiet, thoughtful, considered",
    )
    await store.add_chunk(
        fake_db,
        embedder,
        user_id=user_b,
        scope="user",
        source_type="brand_voice",
        title="B private voice",
        content="secret strategy phrase unique to user B",
    )

    retrieved = await store.retrieve(
        fake_db,
        embedder,
        "secret strategy phrase unique to user B",
        user_a,
        top_k=10,
    )

    assert all("user B" not in chunk["title"] for chunk in retrieved)
    assert all("user B" not in chunk["content"] for chunk in retrieved)


@pytest.mark.asyncio
async def test_mock_campaign_pipeline_generates_complete_outputs(
    fake_db, monkeypatch, tmp_path
) -> None:
    store = FaissKnowledgeStore(tmp_path / "pipeline.index")
    monkeypatch.setattr(pipeline_runner, "_faiss_store", store)
    user_id = ObjectId()
    campaign_id = ObjectId()
    job_id = ObjectId()
    now = datetime.now(timezone.utc)
    await fake_db["campaigns"].insert_one(
        {
            "_id": campaign_id,
            "user_id": user_id,
            "title": "Mock campaign",
            "status": "draft",
            "brief": {
                "product": {
                    "name": "Kora Pour-Over",
                    "category": "Homeware",
                    "description": "Hand-glazed ceramic coffee dripper for home use.",
                    "features": ["Stoneware"],
                    "price": "₹2,400",
                    "usp": "Small-batch craftsmanship",
                },
                "audience": {
                    "location": "India",
                    "age_groups": ["25-34"],
                    "interests": ["Coffee"],
                    "customer_categories": ["Home baristas"],
                },
                "objective_budget": {
                    "objective": "Brand Awareness",
                    "platforms": ["Instagram", "Facebook"],
                    "duration_days": 30,
                    "budget": 25000,
                    "currency": "INR",
                },
                "tone_language": {"tone": "professional", "language": "English"},
                "asset_ids": [],
            },
            "outputs": {},
            "created_at": now,
            "updated_at": now,
        }
    )
    await fake_db["generation_jobs"].insert_one(
        {
            "_id": job_id,
            "user_id": user_id,
            "campaign_id": campaign_id,
            "status": "queued",
            "steps": [
                {"name": name, "status": "pending", "progress_pct": 0}
                for name in pipeline_runner.PIPELINE_STEPS
            ],
            "created_at": now,
            "updated_at": now,
        }
    )

    await pipeline_runner.run_generation_pipeline(fake_db, job_id)

    campaign = await fake_db["campaigns"].find_one({"_id": campaign_id, "user_id": user_id})
    job = await fake_db["generation_jobs"].find_one({"_id": job_id, "user_id": user_id})
    outputs = campaign["outputs"]
    assert campaign["status"] == "ready"
    assert job["status"] == "completed"
    assert len(outputs["personas"]) in (2, 3)
    assert len(outputs["slogans"]) >= 10
    assert len(outputs["variations"]) >= 3
    assert len(outputs["visual_concepts"]) >= 3
    assert len(outputs["calendar_events"]) > 0
    assert outputs["budget_plan"]["is_estimate"] is True
    assert all(
        sum(scene["duration_seconds"] for scene in script["scenes"])
        == script["duration_target"]
        for script in outputs["video_scripts"]
    )
