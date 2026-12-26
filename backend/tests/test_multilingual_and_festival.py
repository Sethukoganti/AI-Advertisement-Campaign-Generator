import io

import pytest
from PIL import Image


async def _setup_campaign(client, email: str):
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Intl Tester"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    camps = await client.get("/api/v1/campaigns/", headers=headers)
    assert camps.status_code == 200
    return headers, camps.json()[0]["id"]


@pytest.mark.asyncio
async def test_multilingual_translation_rtl_and_unicode_pdf(client) -> None:
    headers, campaign_id = await _setup_campaign(client, "multi@example.com")

    bad = await client.post(
        f"/api/v1/campaigns/{campaign_id}/translate",
        json={"language": "Klingon"},
        headers=headers,
    )
    assert bad.status_code == 400

    te_res = await client.post(
        f"/api/v1/campaigns/{campaign_id}/translate",
        json={"language": "Telugu"},
        headers=headers,
    )
    assert te_res.status_code == 200
    assert te_res.json()["language"] == "Telugu"
    assert te_res.json()["is_rtl"] is False
    assert len(te_res.json()["translation"]["slogans"]) >= 1

    ar_res = await client.post(
        f"/api/v1/campaigns/{campaign_id}/translate",
        json={"language": "Arabic"},
        headers=headers,
    )
    assert ar_res.status_code == 200
    assert ar_res.json()["is_rtl"] is True

    list_res = await client.get(f"/api/v1/campaigns/{campaign_id}/translations", headers=headers)
    assert list_res.status_code == 200
    langs = {t["language"] for t in list_res.json()}
    assert {"Telugu", "Arabic"}.issubset(langs)

    pdf_res = await client.get(f"/api/v1/campaigns/{campaign_id}/translations/Telugu/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    for headline in ["తెలుగులో ఆకర్షణీయమైన ప్రకటన", "تصميم إعلان احترافي"]:
        poster = await client.post(
            "/api/v1/assets/posters/render",
            json={
                "template_id": "editorial_ivory",
                "aspect_ratio": "1:1",
                "headline": headline,
                "subheadline": "₹1,499",
                "cta_text": "Shop Now",
            },
            headers=headers,
        )
        assert poster.status_code == 200
        img = Image.open(io.BytesIO(poster.content))
        assert img.size == (1080, 1080)


@pytest.mark.asyncio
async def test_festival_campaign_verified_dates_and_confirmation(client) -> None:
    headers, campaign_id = await _setup_campaign(client, "fest@example.com")

    cat = await client.get("/api/v1/campaigns/festivals/catalog", headers=headers)
    assert cat.status_code == 200
    assert len(cat.json()["occasions"]) >= 18

    diwali = await client.post(
        f"/api/v1/campaigns/{campaign_id}/festival",
        json={
            "occasion_id": "diwali",
            "campaign_year": 2026,
            "region": "India",
            "language": "Hindi",
            "promotional_offer": "25% Off Brass Diyas",
            "duration_days": 14,
        },
        headers=headers,
    )
    assert diwali.status_code == 200
    assert diwali.json()["occasion_date"] == "2026-11-08"
    assert diwali.json()["date_source"] == "verified_calendar"

    eid_missing = await client.post(
        f"/api/v1/campaigns/{campaign_id}/festival",
        json={"occasion_id": "eid", "campaign_year": 2026},
        headers=headers,
    )
    assert eid_missing.status_code == 400
    assert eid_missing.json()["error"]["code"] == "FESTIVAL_DATE_REQUIRED"

    eid_ok = await client.post(
        f"/api/v1/campaigns/{campaign_id}/festival",
        json={
            "occasion_id": "eid",
            "campaign_year": 2026,
            "confirmed_date": "2026-03-20",
            "language": "Urdu",
        },
        headers=headers,
    )
    assert eid_ok.status_code == 200
    assert eid_ok.json()["occasion_date"] == "2026-03-20"
    assert eid_ok.json()["date_source"] == "user_confirmed"
