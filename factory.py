import logging
import time
from typing import AsyncIterator, Optional, Type, TypeVar

from pydantic import BaseModel

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.langfuse_client import get_langfuse_status, trace_ai_operation
from app.core.metrics import AI_ERRORS_TOTAL, AI_REQUEST_DURATION, AI_REQUESTS_TOTAL
from app.providers.base import EmbeddingProvider, ImageProvider, TextProvider
from app.providers.mock_provider import (
    MockEmbeddingProvider,
    MockImageProvider,
    MockTextProvider,
)

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_runtime_text_provider: Optional[str] = None
_runtime_fallback_provider: Optional[str] = None


def set_runtime_text_provider(
    provider: Optional[str],
    fallback: Optional[str] = None,
) -> None:
    global _runtime_text_provider, _runtime_fallback_provider
    _runtime_text_provider = provider.lower().strip() if provider else None
    if fallback is not None:
        cleaned = fallback.lower().strip()
        _runtime_fallback_provider = "" if cleaned in ("", "none") else cleaned


def reset_runtime_text_provider() -> None:
    global _runtime_text_provider, _runtime_fallback_provider
    _runtime_text_provider = None
    _runtime_fallback_provider = None


def _is_eligible_fallback_error(exc: Exception) -> bool:
    if isinstance(exc, AppError):
        if exc.status_code in (429, 502, 503, 504):
            return True
        if exc.code in (
            "GROQ_RATE_LIMIT",
            "GROQ_TIMEOUT",
            "GROQ_ERROR",
            "GEMINI_RATE_LIMIT",
        ):
            return True
        return False
    msg = str(exc).lower()
    return any(tok in msg for tok in ("429", "rate", "timeout", "502", "503", "504", "resource_exhausted", "unavailable"))


class FallbackTextProvider(TextProvider):
    """Wraps a primary real provider with an optional secondary real provider on eligible failures."""

    def __init__(self, primary: TextProvider, fallback: TextProvider) -> None:
        self._primary = primary
        self._fallback = fallback
        self.provider_name = primary.provider_name
        self.model_name = primary.model_name

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        try:
            return await self._primary.generate_structured(system_prompt, user_prompt, schema)
        except Exception as exc:
            if not _is_eligible_fallback_error(exc):
                raise
            logger.warning(
                "Primary text provider '%s' failed with eligible error (%s); falling back to '%s'.",
                self._primary.provider_name,
                type(exc).__name__,
                self._fallback.provider_name,
            )
            return await self._fallback.generate_structured(system_prompt, user_prompt, schema)

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> str:
        try:
            return await self._primary.generate_text(system_prompt, user_prompt, temperature=temperature)
        except Exception as exc:
            if not _is_eligible_fallback_error(exc):
                raise
            logger.warning(
                "Primary text provider '%s' failed with eligible error (%s); falling back to '%s'.",
                self._primary.provider_name,
                type(exc).__name__,
                self._fallback.provider_name,
            )
            return await self._fallback.generate_text(system_prompt, user_prompt, temperature=temperature)

    async def stream_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> AsyncIterator[str]:
        yielded = False
        try:
            async for chunk in self._primary.stream_text(system_prompt, user_prompt, temperature=temperature):
                yielded = True
                yield chunk
        except Exception as exc:
            if yielded or not _is_eligible_fallback_error(exc):
                raise
            logger.warning(
                "Primary stream '%s' failed before first chunk (%s); falling back to '%s'.",
                self._primary.provider_name,
                type(exc).__name__,
                self._fallback.provider_name,
            )
            async for chunk in self._fallback.stream_text(system_prompt, user_prompt, temperature=temperature):
                yield chunk


def _build_single_text_provider(name: str) -> TextProvider:
    settings = get_settings()
    normalized = (name or "mock").lower().strip()
    if normalized == "groq":
        if not settings.groq_api_key:
            raise AppError(
                "GROQ_KEY_MISSING",
                "TEXT_PROVIDER is set to groq, but GROQ_API_KEY is missing in backend/.env.",
                status_code=400,
            )
        from app.providers.groq_provider import GroqTextProvider
        return GroqTextProvider()
    if normalized == "gemini":
        if not settings.gemini_api_key:
            raise AppError(
                "GEMINI_KEY_MISSING",
                "TEXT_PROVIDER is set to gemini, but GEMINI_API_KEY is missing in backend/.env.",
                status_code=400,
            )
        from app.providers.gemini_provider import GeminiTextProvider
        return GeminiTextProvider()
    if normalized == "mock":
        return MockTextProvider()
    raise AppError(
        "INVALID_TEXT_PROVIDER",
        f"Unsupported text provider '{name}'. Supported: gemini, groq, mock.",
        status_code=400,
    )


def get_active_text_provider_name() -> str:
    settings = get_settings()
    return (_runtime_text_provider or settings.text_provider or "mock").lower().strip()


def get_active_fallback_provider_name() -> str:
    settings = get_settings()
    if _runtime_fallback_provider is not None:
        return _runtime_fallback_provider
    return (settings.text_fallback_provider or "").lower().strip()


class InstrumentedTextProvider(TextProvider):
    """Records Prometheus metrics and optional Langfuse traces around any TextProvider."""

    def __init__(self, inner: TextProvider) -> None:
        self._inner = inner
        self.provider_name = inner.provider_name
        self.model_name = inner.model_name

    def __getattr__(self, name: str):
        return getattr(self._inner, name)

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        start = time.perf_counter()
        op = f"structured:{schema.__name__}"
        with trace_ai_operation(
            operation=op,
            provider=self.provider_name,
            model=self.model_name,
        ):
            try:
                res = await self._inner.generate_structured(system_prompt, user_prompt, schema)
                AI_REQUESTS_TOTAL.labels(provider=self.provider_name, operation=op, status="success").inc()
                return res
            except Exception as exc:
                AI_REQUESTS_TOTAL.labels(provider=self.provider_name, operation=op, status="error").inc()
                AI_ERRORS_TOTAL.labels(provider=self.provider_name, error_category=type(exc).__name__).inc()
                raise
            finally:
                AI_REQUEST_DURATION.labels(provider=self.provider_name, operation=op).observe(time.perf_counter() - start)

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> str:
        start = time.perf_counter()
        with trace_ai_operation(
            operation="generate_text",
            provider=self.provider_name,
            model=self.model_name,
        ):
            try:
                res = await self._inner.generate_text(system_prompt, user_prompt, temperature=temperature)
                AI_REQUESTS_TOTAL.labels(provider=self.provider_name, operation="text", status="success").inc()
                return res
            except Exception as exc:
                AI_REQUESTS_TOTAL.labels(provider=self.provider_name, operation="text", status="error").inc()
                AI_ERRORS_TOTAL.labels(provider=self.provider_name, error_category=type(exc).__name__).inc()
                raise
            finally:
                AI_REQUEST_DURATION.labels(provider=self.provider_name, operation="text").observe(time.perf_counter() - start)

    async def stream_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> AsyncIterator[str]:
        start = time.perf_counter()
        with trace_ai_operation(
            operation="stream_text",
            provider=self.provider_name,
            model=self.model_name,
        ):
            try:
                async for chunk in self._inner.stream_text(system_prompt, user_prompt, temperature=temperature):
                    yield chunk
                AI_REQUESTS_TOTAL.labels(provider=self.provider_name, operation="stream", status="success").inc()
            except Exception as exc:
                AI_REQUESTS_TOTAL.labels(provider=self.provider_name, operation="stream", status="error").inc()
                AI_ERRORS_TOTAL.labels(provider=self.provider_name, error_category=type(exc).__name__).inc()
                raise
            finally:
                AI_REQUEST_DURATION.labels(provider=self.provider_name, operation="stream").observe(time.perf_counter() - start)


def get_text_provider(provider_override: Optional[str] = None) -> TextProvider:
    primary_name = (provider_override or get_active_text_provider_name()).lower().strip()
    primary = _build_single_text_provider(primary_name)

    if provider_override is not None:
        return InstrumentedTextProvider(primary)

    fallback_name = get_active_fallback_provider_name()
    if (
        fallback_name
        and fallback_name != primary_name
        and fallback_name in ("gemini", "groq")
        and primary_name in ("gemini", "groq")
    ):
        settings = get_settings()
        has_key = (
            bool(settings.gemini_api_key)
            if fallback_name == "gemini"
            else bool(settings.groq_api_key)
        )
        if has_key:
            fallback = _build_single_text_provider(fallback_name)
            return InstrumentedTextProvider(FallbackTextProvider(primary, fallback))

    return InstrumentedTextProvider(primary)


def get_text_provider_status() -> dict:
    settings = get_settings()
    active = get_active_text_provider_name()
    fallback = get_active_fallback_provider_name()

    gemini_available = bool(settings.gemini_api_key)
    groq_available = bool(settings.groq_api_key)

    if active == "groq":
        active_model = settings.groq_text_model or "llama-3.3-70b-versatile"
        active_configured = groq_available
    elif active == "gemini":
        active_model = settings.gemini_text_model or "gemini-2.5-flash"
        active_configured = gemini_available
    else:
        active_model = "mock-text-v1"
        active_configured = True

    fallback_active = (
        fallback in ("gemini", "groq")
        and fallback != active
        and active in ("gemini", "groq")
        and ((fallback == "gemini" and gemini_available) or (fallback == "groq" and groq_available))
    )

    return {
        "active_provider": active,
        "active_model": active_model,
        "active_configured": active_configured,
        "is_mock": active == "mock",
        "fallback_provider": fallback or None,
        "fallback_active": fallback_active,
        "providers": {
            "gemini": {
                "available": gemini_available,
                "model": settings.gemini_text_model,
            },
            "groq": {
                "available": groq_available,
                "model": settings.groq_text_model or "llama-3.3-70b-versatile",
            },
            "mock": {
                "available": True,
                "model": "mock-text-v1",
            },
        },
        "image_provider": get_image_provider_status(),
        "embedding_provider": {
            "provider": settings.embedding_provider,
            "is_mock": settings.embedding_provider == "mock",
            "model": settings.gemini_embedding_model if settings.embedding_provider == "gemini" else "mock-hash-v1",
        },
        "observability": {
            "langfuse": get_langfuse_status(),
            "prometheus_enabled": settings.prometheus_enabled,
        },
    }


async def test_text_provider(provider_name: Optional[str] = None) -> dict:
    target = (provider_name or get_active_text_provider_name()).lower().strip()
    start = time.perf_counter()
    provider = _build_single_text_provider(target)
    reply = await provider.generate_text(
        "You are a concise health-check assistant.",
        "Reply with the single word: OK",
        temperature=0.0,
    )
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    return {
        "provider": provider.provider_name,
        "model": provider.model_name,
        "ok": bool(reply),
        "is_mock": provider.provider_name == "mock",
        "latency_ms": latency_ms,
        "sample": reply[:80],
    }


def get_image_provider() -> ImageProvider:
    settings = get_settings()
    provider_name = (settings.image_provider or "mock").lower()
    if provider_name == "huggingface" and settings.hf_token and settings.hf_image_model:
        from app.providers.huggingface_provider import HuggingFaceImageProvider
        return HuggingFaceImageProvider()
    if provider_name == "gemini" and settings.gemini_api_key and settings.gemini_image_model:
        from app.providers.gemini_provider import GeminiImageProvider
        return GeminiImageProvider()
    return MockImageProvider()


def get_image_provider_status() -> dict:
    """Return non-secret status metadata about the configured poster image provider."""
    settings = get_settings()
    provider_name = (settings.image_provider or "mock").lower()
    if provider_name == "huggingface":
        has_key = bool(settings.hf_token)
        has_model = bool(settings.hf_image_model)
        return {
            "provider": "huggingface",
            "model": settings.hf_image_model or None,
            "configured": has_key and has_model,
            "is_mock": False,
            "missing_key": not has_key,
            "missing_model": not has_model,
            "supports_reference_images": False,
        }
    if provider_name == "gemini":
        has_key = bool(settings.gemini_api_key)
        has_model = bool(settings.gemini_image_model)
        return {
            "provider": "gemini",
            "model": settings.gemini_image_model or None,
            "configured": has_key and has_model,
            "is_mock": False,
            "missing_key": not has_key,
            "missing_model": not has_model,
            "supports_reference_images": True,
        }
    return {
        "provider": "mock",
        "model": "mock-preview",
        "configured": True,
        "is_mock": True,
        "missing_key": False,
        "missing_model": False,
        "supports_reference_images": True,
    }


def resolve_poster_image_provider() -> tuple[ImageProvider, bool, str, str]:
    """Return (provider, is_mock, model_name, provider_label) and raise clear errors on misconfiguration."""
    settings = get_settings()
    provider_name = (settings.image_provider or "mock").lower()
    if provider_name == "huggingface":
        if not settings.hf_token:
            raise AppError(
                "HF_TOKEN_MISSING",
                "IMAGE_PROVIDER is set to huggingface, but HF_TOKEN is missing in backend/.env.",
                status_code=400,
            )
        if not settings.hf_image_model:
            raise AppError(
                "HF_MODEL_MISSING",
                "IMAGE_PROVIDER is set to huggingface, but HF_IMAGE_MODEL is missing in backend/.env.",
                status_code=400,
            )
        from app.providers.huggingface_provider import HuggingFaceImageProvider
        return HuggingFaceImageProvider(), False, settings.hf_image_model, "huggingface"
    if provider_name == "gemini":
        if not settings.gemini_api_key:
            raise AppError(
                "GEMINI_KEY_MISSING",
                "IMAGE_PROVIDER is set to gemini, but GEMINI_API_KEY is missing in backend/.env.",
                status_code=400,
            )
        if not settings.gemini_image_model:
            raise AppError(
                "GEMINI_MODEL_MISSING",
                "IMAGE_PROVIDER is set to gemini, but GEMINI_IMAGE_MODEL is missing in backend/.env.",
                status_code=400,
            )
        from app.providers.gemini_provider import GeminiImageProvider
        return GeminiImageProvider(), False, settings.gemini_image_model, "gemini"
    return MockImageProvider(), True, "mock-preview", "mock"


def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    if settings.embedding_provider == "gemini" and settings.gemini_api_key:
        from app.providers.gemini_provider import GeminiEmbeddingProvider
        return GeminiEmbeddingProvider()
    return MockEmbeddingProvider()
