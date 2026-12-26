import hashlib
import logging
import re
import time
import uuid
from contextlib import contextmanager
from typing import Any, Dict, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_SECRET_PATTERN = re.compile(r"(Bearer\s+[A-Za-z0-9\-_\.]+|gsk_[A-Za-z0-9]+|AIza[A-Za-z0-9\-_]+|hf_[A-Za-z0-9]+)")


def redact_sensitive_text(text: str) -> str:
    if not text:
        return ""
    return _SECRET_PATTERN.sub("[REDACTED]", text)


def pseudonymous_user_id(raw_user_id: str) -> str:
    return hashlib.sha256(str(raw_user_id).encode("utf-8")).hexdigest()[:16]


def get_langfuse_client():
    settings = get_settings()
    if not settings.langfuse_enabled:
        return None
    if not settings.langfuse_public_key or not settings.langfuse_secret_key:
        return None
    try:
        from langfuse import Langfuse

        return Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host or "https://cloud.langfuse.com",
        )
    except Exception as exc:
        logger.warning("Langfuse initialization skipped: %s", exc)
        return None


def get_langfuse_status() -> dict:
    settings = get_settings()
    configured = bool(
        settings.langfuse_enabled
        and settings.langfuse_public_key
        and settings.langfuse_secret_key
    )
    return {
        "enabled": settings.langfuse_enabled,
        "configured": configured,
        "host": settings.langfuse_host if settings.langfuse_enabled else None,
    }


@contextmanager
def trace_ai_operation(
    *,
    operation: str,
    provider: str,
    model: str,
    user_id: Optional[str] = None,
    campaign_id: Optional[str] = None,
    prompt_version: str = "v1",
    metadata: Optional[Dict[str, Any]] = None,
):
    trace_id = uuid.uuid4().hex
    start = time.perf_counter()
    client = get_langfuse_client()
    span_ctx: Dict[str, Any] = {
        "trace_id": trace_id,
        "success": True,
        "error_category": None,
        "tokens": None,
    }
    try:
        yield span_ctx
    except Exception as exc:
        span_ctx["success"] = False
        span_ctx["error_category"] = type(exc).__name__
        raise
    finally:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        if client is not None:
            try:
                safe_meta = {
                    "operation": operation,
                    "provider": provider,
                    "model": model,
                    "prompt_version": prompt_version,
                    "campaign_id": campaign_id,
                    "duration_ms": duration_ms,
                    "success": span_ctx["success"],
                    "error_category": span_ctx["error_category"],
                    **(metadata or {}),
                }
                if hasattr(client, "trace"):
                    client.trace(
                        id=trace_id,
                        name=operation,
                        user_id=pseudonymous_user_id(user_id) if user_id else None,
                        metadata=safe_meta,
                    )
                client.flush()
            except Exception as exc:
                logger.debug("Langfuse trace flush ignored: %s", exc)

