from unittest.mock import MagicMock, patch

import pytest

from app.core.config import get_settings
from app.core.langfuse_client import pseudonymous_user_id, redact_sensitive_text, trace_ai_operation


def test_langfuse_redaction_and_pseudonymous_id() -> None:
    raw = "Authorization: Bearer abc.def.ghi key=gsk_secret12345"
    redacted = redact_sensitive_text(raw)
    assert "abc.def.ghi" not in redacted
    assert "gsk_secret12345" not in redacted
    assert "[REDACTED]" in redacted

    pid = pseudonymous_user_id("user-12345")
    assert len(pid) == 16
    assert "user-12345" not in pid


def test_langfuse_tracing_gracefully_noops_when_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGFUSE_ENABLED", "false")
    get_settings.cache_clear()
    with trace_ai_operation(operation="test_op", provider="mock", model="mock-v1") as span:
        assert span["trace_id"]
    assert span["success"] is True


def test_langfuse_tracing_emits_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGFUSE_ENABLED", "true")
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk_test")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk_test")
    get_settings.cache_clear()

    mock_client = MagicMock()
    with patch("langfuse.Langfuse", return_value=mock_client):
        with trace_ai_operation(
            operation="campaign_gen",
            provider="groq",
            model="llama-3.3-70b-versatile",
            user_id="user-99",
            campaign_id="camp-1",
        ):
            pass

    mock_client.trace.assert_called_once()
    mock_client.flush.assert_called_once()


@pytest.mark.asyncio
async def test_prometheus_metrics_endpoint_and_ai_counters(client) -> None:
    # Hit health and providers to generate metrics
    health = await client.get("/api/v1/health")
    assert health.status_code == 200

    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "metrics@example.com", "password": "Password123!", "full_name": "Metrics Tester"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    await client.post("/api/v1/providers/test", json={"provider": "mock"}, headers=headers)

    metrics_res = await client.get("/metrics")
    assert metrics_res.status_code == 200
    body = metrics_res.text
    assert "atelier_http_requests_total" in body
    assert "atelier_http_request_duration_seconds" in body
    assert "atelier_ai_requests_total" in body
    assert "atelier_uptime_seconds" in body

