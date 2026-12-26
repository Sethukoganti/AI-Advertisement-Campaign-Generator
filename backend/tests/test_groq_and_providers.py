from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import groq
import httpx
import pytest
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.errors import AppError
from app.providers.factory import (
    get_text_provider,
    reset_runtime_text_provider,
)
from app.providers.groq_provider import GroqTextProvider, _groq_response_cache
from app.schemas.generation import ReportSummaryOutput


class _SimpleSchema(BaseModel):
    headline: str
    score: int


@pytest.fixture(autouse=True)
def _reset_provider_state():
    _groq_response_cache.clear()
    reset_runtime_text_provider()
    yield
    _groq_response_cache.clear()
    reset_runtime_text_provider()


def test_groq_provider_requires_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "")
    get_settings.cache_clear()
    with pytest.raises(AppError) as exc_info:
        GroqTextProvider()
    assert exc_info.value.code == "GROQ_KEY_MISSING"


def test_text_provider_does_not_silently_fallback_to_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEXT_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "")
    get_settings.cache_clear()
    with pytest.raises(AppError) as exc_info:
        get_text_provider()
    assert exc_info.value.code == "GROQ_KEY_MISSING"


@pytest.mark.asyncio
async def test_groq_structured_generation_and_schema_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setenv("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile")
    get_settings.cache_clear()

    provider = GroqTextProvider()
    fake_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content='{"headline": "Crafted for Mornings", "score": 92}')
            )
        ]
    )
    provider._client.chat.completions.create = AsyncMock(return_value=fake_response)

    result = await provider.generate_structured("system", "user", _SimpleSchema)
    assert result.headline == "Crafted for Mornings"
    assert result.score == 92


@pytest.mark.asyncio
async def test_groq_auth_error_mapped_cleanly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "gsk_invalid")
    get_settings.cache_clear()

    provider = GroqTextProvider(max_retries=1)
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp = httpx.Response(401, request=req)
    provider._client.chat.completions.create = AsyncMock(
        side_effect=groq.AuthenticationError("Invalid API Key", response=resp, body=None)
    )

    with pytest.raises(AppError) as exc_info:
        await provider.generate_text("system", "hello")
    assert exc_info.value.code == "GROQ_AUTH_ERROR"
    assert exc_info.value.status_code == 401
    assert "gsk_invalid" not in exc_info.value.message


@pytest.mark.asyncio
async def test_fallback_between_groq_and_gemini_on_rate_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEXT_PROVIDER", "groq")
    monkeypatch.setenv("TEXT_FALLBACK_PROVIDER", "gemini")
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test")
    monkeypatch.setenv("GEMINI_API_KEY", "gm_test")
    get_settings.cache_clear()

    with patch("app.providers.gemini_provider.genai.Client") as mock_genai:
        mock_genai.return_value = MagicMock()
        provider = get_text_provider()

    provider._inner._primary.generate_structured = AsyncMock(
        side_effect=AppError("GROQ_RATE_LIMIT", "Rate limited", status_code=429)
    )
    expected = ReportSummaryOutput(
        executive_summary="Fallback summary",
        kpis=["CTR", "ROAS", "CPC"],
        risks_and_mitigations=[
            "Creative fatigue -> rotate weekly",
            "Budget concentration -> rebalance weekly",
        ],
    )
    provider._inner._fallback.generate_structured = AsyncMock(return_value=expected)

    result = await provider.generate_structured("sys", "usr", ReportSummaryOutput)
    assert result.executive_summary == "Fallback summary"
    provider._inner._fallback.generate_structured.assert_awaited_once()


@pytest.mark.asyncio
async def test_provider_endpoints_require_auth_and_work(client, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "")
    get_settings.cache_clear()
    unauth = await client.get("/api/v1/providers/status")
    assert unauth.status_code == 401

    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "prov@example.com", "password": "Password123!", "full_name": "Provider Tester"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    status_res = await client.get("/api/v1/providers/status", headers=auth_headers)
    assert status_res.status_code == 200
    data = status_res.json()
    assert data["active_provider"] == "mock"
    assert "groq" in data["providers"]
    assert "gemini" in data["providers"]

    test_res = await client.post("/api/v1/providers/test", json={"provider": "mock"}, headers=auth_headers)
    assert test_res.status_code == 200
    assert test_res.json()["ok"] is True
    assert test_res.json()["is_mock"] is True

    bad_select = await client.post(
        "/api/v1/providers/select",
        json={"provider": "groq", "fallback_provider": "none"},
        headers=auth_headers,
    )
    assert bad_select.status_code == 400
    assert bad_select.json()["error"]["code"] == "PROVIDER_UNAVAILABLE"
