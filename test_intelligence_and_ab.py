import pytest

from app.services.ab_testing_service import compute_variant_kpis, two_proportion_z_test


async def _setup_user_and_campaign(client, email: str):
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Intel Tester"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    camps = await client.get("/api/v1/campaigns/", headers=headers)
    assert camps.status_code == 200
    return headers, camps.json()[0]["id"]


def test_ab_kpi_zero_denominator_and_significance_guard() -> None:
    kpis = compute_variant_kpis(
        impressions=0,
        reach=0,
        clicks=0,
        conversions=0,
        engagements=0,
        spend=0.0,
        revenue=0.0,
    )
    assert kpis["ctr"] == 0.0
    assert kpis["cpc"] == 0.0
    assert kpis["roas"] == 0.0
    assert kpis["roi"] == 0.0

    small = two_proportion_z_test(5, 20, 10, 20, min_sample=100)
    assert small["sufficient_sample"] is False
    assert small["statistically_significant"] is False
    assert small["winner"] == "inconclusive"

    sig = two_proportion_z_test(20, 1000, 65, 1000, min_sample=100)
    assert sig["sufficient_sample"] is True
    assert sig["statistically_significant"] is True
    assert sig["winner"] == "B"


@pytest.mark.asyncio
async def test_ad_quality_scoring_and_improvement_proposal(client) -> None:
    headers, cid = await _setup_user_and_campaign(client, "qual@example.com")

    eval_res = await client.post(
        f"/api/v1/campaigns/{cid}/evaluate",
        json={
            "headline": "Handcrafted Brassware for Modern Homes",
            "body_copy": "Thoughtfully forged for everyday warmth and lasting durability.",
            "cta": "Explore Now",
            "platform": "Instagram",
        },
        headers=headers,
    )
    assert eval_res.status_code == 200
    report = eval_res.json()["report"]
    assert 0 <= report["overall_score"] <= 100
    assert len(report["category_scores"]) == 10
    assert "Heuristic" in report["disclaimer"]

    imp_res = await client.post(
        f"/api/v1/campaigns/{cid}/evaluate/improve",
        json={
            "headline": "Handcrafted Brassware",
            "body_copy": "Good quality.",
            "cta": "Click",
            "weaknesses": report["weaknesses"],
        },
        headers=headers,
    )
    assert imp_res.status_code == 200
    assert imp_res.json()["requires_user_approval"] is True
    assert imp_res.json()["proposal"]["improved_headline"]


@pytest.mark.asyncio
async def test_competitor_analysis_ssrf_protection_and_report(client) -> None:
    headers, cid = await _setup_user_and_campaign(client, "comp@example.com")

    # SSRF check: localhost / private IP must be blocked
    ssrf_res = await client.post(
        "/api/v1/competitors/analyze",
        json={
            "campaign_id": cid,
            "competitor_name": "Local Probe",
            "website_url": "http://127.0.0.1:8000/api/v1/health",
        },
        headers=headers,
    )
    assert ssrf_res.status_code == 400
    assert ssrf_res.json()["error"]["code"] == "UNSAFE_URL"

    ok_res = await client.post(
        "/api/v1/competitors/analyze",
        json={
            "campaign_id": cid,
            "competitor_name": "Artisan Brass Co.",
            "product_description": "Mass-produced brass lamps",
            "ad_text": "Buy lamps today at great prices!",
        },
        headers=headers,
    )
    assert ok_res.status_code == 201
    data = ok_res.json()
    assert data["report"]["competitor_name"] == "Artisan Brass Co."
    assert len(data["report"]["swot"]["strengths"]) >= 1


@pytest.mark.asyncio
async def test_ab_experiment_lifecycle_csv_and_analysis(client) -> None:
    headers, cid = await _setup_user_and_campaign(client, "ab@example.com")

    exp = await client.post(
        "/api/v1/experiments/",
        json={
            "campaign_id": cid,
            "name": "Diwali Hook Test",
            "platform": "Instagram",
            "variant_a": {"headline": "Warmth of Brass", "description": "Handcrafted", "cta": "Shop"},
            "variant_b": {"headline": "Light Up Diwali", "description": "Festive glow", "cta": "Order Now"},
        },
        headers=headers,
    )
    assert exp.status_code == 201
    eid = exp.json()["id"]

    csv_payload = (
        "variant,impressions,reach,clicks,conversions,engagements,spend,revenue\n"
        "A,1000,850,25,3,90,1000,2400\n"
        "B,1000,880,68,12,140,1000,6000\n"
    )
    imp = await client.post(
        f"/api/v1/experiments/{eid}/metrics/import-csv",
        json={"csv_text": csv_payload},
        headers=headers,
    )
    assert imp.status_code == 201
    assert imp.json()["kpis"]["B"]["ctr"] == 6.8
    assert imp.json()["kpis"]["B"]["roas"] == 6.0
    assert imp.json()["significance"]["ctr"]["statistically_significant"] is True
    assert imp.json()["significance"]["ctr"]["winner"] == "B"

    analyzed = await client.post(f"/api/v1/experiments/{eid}/analyze", headers=headers)
    assert analyzed.status_code == 200
    assert "Variant B" in analyzed.json()["analysis"]["winning_recommendation"]

