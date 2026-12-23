import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_login_and_me(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "founder@example.com",
            "password": "StrongPassword123!",
            "full_name": "Aarav Mehta",
        },
    )
    assert reg.status_code == 201
    body = reg.json()
    assert body["user"]["email"] == "founder@example.com"
    token = body["access_token"]

    demos = await client.get("/api/v1/campaigns/", headers={"Authorization": f"Bearer {token}"})
    assert demos.status_code == 200
    assert any(campaign["is_demo"] for campaign in demos.json())

    # Duplicate email returns 409
    dup = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "founder@example.com",
            "password": "StrongPassword123!",
            "full_name": "Aarav Mehta",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_EXISTS"

    # Login succeeds
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "founder@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    assert login.json()["access_token"]

    # /me requires valid token
    me_ok = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_ok.status_code == 200
    assert me_ok.json()["full_name"] == "Aarav Mehta"

    me_unauth = await client.get("/api/v1/auth/me")
    assert me_unauth.status_code == 401
