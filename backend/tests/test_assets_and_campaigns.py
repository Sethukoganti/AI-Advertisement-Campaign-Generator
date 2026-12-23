import io

import pytest
from httpx import AsyncClient
from PIL import Image


async def _register_user(client: AsyncClient, email: str) -> str:
    res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Test User"},
    )
    assert res.status_code == 201
    return res.json()["access_token"]


def _make_png_bytes(color: tuple[int, int, int] = (123, 45, 38)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (64, 64), color=color)
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.asyncio
async def test_upload_image_and_ownership(client: AsyncClient) -> None:
    token_a = await _register_user(client, "usera@example.com")
    token_b = await _register_user(client, "userb@example.com")

    # Reject non-image payload disguised as .png
    bad = await client.post(
        "/api/v1/assets/upload",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("fake.png", b"not-a-real-image", "image/png")},
        data={"kind": "product_photo"},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"

    # Valid PNG upload succeeds and extracts dominant color
    png_bytes = _make_png_bytes((123, 45, 38))
    ok = await client.post(
        "/api/v1/assets/upload",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("product.png", png_bytes, "image/png")},
        data={"kind": "product_photo"},
    )
    assert ok.status_code == 201
    asset = ok.json()
    assert asset["width"] == 64
    assert asset["dominant_colors"][0] == "#7B2D26"

    metadata = await client.get(
        f"/api/v1/assets/{asset['id']}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert metadata.status_code == 200
    assert metadata.json()["kind"] == "product_photo"

    # User B cannot access User A's asset
    forbidden = await client.get(
        asset["url"],
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert forbidden.status_code == 404
    forbidden_metadata = await client.get(
        f"/api/v1/assets/{asset['id']}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert forbidden_metadata.status_code == 404

    # User A can delete their asset
    deleted = await client.delete(
        f"/api/v1/assets/{asset['id']}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert deleted.status_code == 204


@pytest.mark.asyncio
async def test_campaign_crud_and_isolation(client: AsyncClient) -> None:
    token_a = await _register_user(client, "campa@example.com")
    token_b = await _register_user(client, "campb@example.com")

    created = await client.post(
        "/api/v1/campaigns/",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "brief": {
                "product": {
                    "name": "Kora Ceramic Pour-Over",
                    "category": "Homeware",
                    "description": "Hand-glazed stoneware coffee dripper crafted in Jaipur.",
                    "features": ["Heat-retaining stoneware", "Dishwasher safe"],
                    "price": "₹2,400",
                    "usp": "Small-batch artisanal glaze",
                }
            }
        },
    )
    assert created.status_code == 201
    camp = created.json()
    assert camp["title"] == "Kora Ceramic Pour-Over"
    assert camp["status"] == "draft"

    # Duplicate works
    dup = await client.post(
        f"/api/v1/campaigns/{camp['id']}/duplicate",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert dup.status_code == 201
    assert "(Copy)" in dup.json()["title"]

    # User B cannot see User A's campaign
    other = await client.get(
        f"/api/v1/campaigns/{camp['id']}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert other.status_code == 404
