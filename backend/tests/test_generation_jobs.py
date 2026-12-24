from datetime import datetime, timezone

import pytest
from bson import ObjectId
from httpx import AsyncClient

import app.api.v1.generate as generate_api
from app.workers.pipeline_runner import PIPELINE_STEPS


async def _create_campaign(client: AsyncClient) -> tuple[str, str]:
    registered = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "jobs@example.com",
            "password": "Password123!",
            "full_name": "Job Tester",
        },
    )
    token = registered.json()["access_token"]
    created = await client.post(
        "/api/v1/campaigns/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "brief": {
                "product": {
                    "name": "Kora Pour-Over",
                    "category": "Homeware",
                    "description": "A carefully made ceramic coffee dripper.",
                }
            }
        },
    )
    return token, created.json()["id"]


def _job_doc(user_id: ObjectId, campaign_id: ObjectId, status: str) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "user_id": user_id,
        "campaign_id": campaign_id,
        "status": status,
        "current_step": PIPELINE_STEPS[0],
        "steps": [
            {
                "name": step,
                "status": "failed" if status == "failed" and step == PIPELINE_STEPS[0] else "pending",
                "progress_pct": 0,
            }
            for step in PIPELINE_STEPS
        ],
        "created_at": now,
        "updated_at": now,
    }


@pytest.mark.asyncio
async def test_generation_reuses_active_job_and_retries_only_failures(
    client: AsyncClient, fake_db, monkeypatch,
) -> None:
    token, campaign_id = await _create_campaign(client)
    campaign_oid = ObjectId(campaign_id)
    user = await fake_db["users"].find_one({"email": "jobs@example.com"})
    headers = {"Authorization": f"Bearer {token}"}
    active = _job_doc(user["_id"], campaign_oid, "running")
    active["_id"] = ObjectId()
    await fake_db["generation_jobs"].insert_one(active)

    started = await client.post(
        f"/api/v1/generate/campaigns/{campaign_id}",
        headers=headers,
    )
    assert started.status_code == 202
    assert started.json()["id"] == str(active["_id"])
    assert await fake_db["generation_jobs"].count_documents({"campaign_id": campaign_oid}) == 1

    active_retry = await client.post(
        f"/api/v1/generate/jobs/{active['_id']}/retry",
        headers=headers,
    )
    assert active_retry.status_code == 409

    async def no_op_pipeline(*_args) -> None:
        return None

    monkeypatch.setattr(generate_api, "run_generation_pipeline", no_op_pipeline)
    failed = _job_doc(user["_id"], campaign_oid, "failed")
    failed["_id"] = ObjectId()
    await fake_db["generation_jobs"].insert_one(failed)
    retry = await client.post(
        f"/api/v1/generate/jobs/{failed['_id']}/retry",
        headers=headers,
    )
    assert retry.status_code == 200
    assert retry.json()["status"] == "queued"
