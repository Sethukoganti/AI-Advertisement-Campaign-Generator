import asyncio
import hashlib
import json
import re
from typing import AsyncIterator, Dict, Optional, Type, TypeVar

import groq
from groq import AsyncGroq
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.errors import AppError
from app.providers.base import TextProvider

T = TypeVar("T", bound=BaseModel)

GROQ_FALLBACK_MODELS = (
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
)

_groq_response_cache: Dict[str, str] = {}


def _map_groq_error(exc: Exception, model: str) -> AppError:
    raw = str(exc)
    lower = raw.lower()
    if isinstance(exc, groq.AuthenticationError) or "401" in lower or "invalid api key" in lower:
        return AppError(
            "GROQ_AUTH_ERROR",
            "Groq API key is missing or invalid. Check GROQ_API_KEY in backend/.env.",
            status_code=401,
        )
    if isinstance(exc, groq.RateLimitError) or "429" in lower or "rate limit" in lower:
        return AppError(
            "GROQ_RATE_LIMIT",
            "Groq rate limit exceeded. Please wait a moment and try again.",
            status_code=429,
        )
    if isinstance(exc, (groq.APITimeoutError, asyncio.TimeoutError)) or "timed out" in lower:
        return AppError(
            "GROQ_TIMEOUT",
            "Groq request timed out. Please retry or check network connectivity.",
            status_code=504,
        )
    if isinstance(exc, groq.NotFoundError) or "model_not_found" in lower or "decommissioned" in lower:
        return AppError(
            "GROQ_MODEL_ERROR",
            f"Configured Groq model '{model}' is unavailable or unsupported.",
            status_code=400,
        )
    if isinstance(exc, groq.BadRequestError):
        return AppError(
            "GROQ_BAD_REQUEST",
            f"Groq rejected the request: {raw[:240]}",
            status_code=400,
        )
    return AppError(
        "GROQ_ERROR",
        f"Groq text generation failed: {raw[:240]}",
        status_code=502,
    )


def _is_retryable_groq_error(exc: Exception) -> bool:
    if isinstance(exc, (groq.RateLimitError, groq.APITimeoutError, groq.InternalServerError, groq.APIConnectionError, asyncio.TimeoutError)):
        return True
    msg = str(exc).lower()
    return any(tok in msg for tok in ("429", "rate", "timeout", "502", "503", "504", "connection", "json_validate_failed", "failed to validate json"))


class GroqTextProvider(TextProvider):
    """Groq Cloud text generation provider using the official AsyncGroq SDK."""

    provider_name = "groq"

    def __init__(
        self,
        *,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        max_retries: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        resolved_key = api_key if api_key is not None else settings.groq_api_key
        resolved_model = model or settings.groq_text_model or "llama-3.3-70b-versatile"
        resolved_timeout = timeout_seconds if timeout_seconds is not None else settings.groq_timeout_seconds
        resolved_retries = max_retries if max_retries is not None else settings.groq_max_retries

        if not resolved_key:
            raise AppError(
                "GROQ_KEY_MISSING",
                "GROQ_API_KEY is not configured. Add it to backend/.env or switch TEXT_PROVIDER.",
                status_code=400,
            )

        self.model_name = resolved_model
        self._timeout = max(1.0, float(resolved_timeout))
        self._max_retries = max(1, int(resolved_retries))
        self._client = AsyncGroq(
            api_key=resolved_key,
            timeout=self._timeout,
            max_retries=0,
        )

    def _candidate_models(self) -> list[str]:
        candidates = [self.model_name]
        for fallback in GROQ_FALLBACK_MODELS:
            if fallback not in candidates:
                candidates.append(fallback)
        return candidates

    def _parse_retry_after(self, exc: Exception, default_delay: float) -> float:
        resp = getattr(exc, "response", None)
        headers = getattr(resp, "headers", None) if resp is not None else None
        if headers:
            ra = headers.get("retry-after")
            if ra:
                try:
                    return min(max(float(ra) + 0.5, 1.0), 35.0)
                except ValueError:
                    pass
        m = re.search(r"try again in\s+([0-9]+(?:\.[0-9]+)?)s", str(exc), re.IGNORECASE)
        if m:
            return min(max(float(m.group(1)) + 0.5, 1.0), 35.0)
        return min(default_delay, 35.0)

    async def _call_with_retry(self, fn):
        models = self._candidate_models()
        last_exc: Optional[Exception] = None
        max_attempts = max(self._max_retries, 5)
        for model_idx, active_model in enumerate(models):
            delay = 1.0
            for attempt in range(max_attempts):
                try:
                    return await asyncio.wait_for(fn(active_model), timeout=self._timeout + 2.0)
                except Exception as exc:
                    last_exc = exc
                    is_model_missing = (
                        isinstance(exc, groq.NotFoundError)
                        or "model_not_found" in str(exc).lower()
                        or "decommissioned" in str(exc).lower()
                    )
                    is_json_fail = (
                        "json_validate_failed" in str(exc).lower()
                        or "failed to validate json" in str(exc).lower()
                    )
                    if (is_model_missing or is_json_fail) and model_idx < len(models) - 1:
                        break
                    is_rate_limit = isinstance(exc, groq.RateLimitError) or "429" in str(exc).lower()
                    allowed_attempts = max_attempts if is_rate_limit else self._max_retries
                    if attempt >= allowed_attempts - 1 or not _is_retryable_groq_error(exc):
                        raise _map_groq_error(exc, active_model) from exc
                    if is_rate_limit:
                        wait_s = self._parse_retry_after(exc, delay)
                    else:
                        wait_s = delay
                    await asyncio.sleep(wait_s)
                    delay *= 2.0
        raise _map_groq_error(last_exc or RuntimeError("Groq request failed"), self.model_name)

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        cache_key = hashlib.sha256(
            f"groq:{self.model_name}:{schema.__name__}:{system_prompt}:{user_prompt}".encode("utf-8")
        ).hexdigest()
        if cache_key in _groq_response_cache:
            return schema.model_validate_json(_groq_response_cache[cache_key])

        schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
        required_keys = ", ".join(schema.model_fields.keys())
        structured_system = (
            f"{system_prompt}\n\n"
            "You MUST respond with a single valid JSON object matching this JSON Schema exactly. "
            f"Include ALL required top-level keys ({required_keys}) and keep copy concise so no trailing keys are omitted. "
            "Do not include markdown fences or commentary.\n"
            f"JSON Schema:\n{schema_json}"
        )

        prompt_text = user_prompt
        last_error: Optional[Exception] = None

        for attempt in range(3):
            async def _invoke(model_id: str = self.model_name):
                return await self._client.chat.completions.create(
                    model=model_id,
                    messages=[
                        {"role": "system", "content": structured_system},
                        {"role": "user", "content": prompt_text},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.5,
                )

            response = await self._call_with_retry(_invoke)
            raw_json = (response.choices[0].message.content or "{}").strip()
            try:
                parsed = schema.model_validate_json(raw_json)
                _groq_response_cache[cache_key] = parsed.model_dump_json()
                return parsed
            except (ValidationError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < 2:
                    prompt_text = (
                        f"{user_prompt}\n\nPrevious JSON failed schema validation with error:\n"
                        f"{exc}\nFix the exact fields above (ensure X posts <= 280 chars total including hashtags+CTA, "
                        "and video_scripts scene duration_seconds sum exactly to duration_target 15, 30, 60). "
                        "Return a corrected JSON object matching the schema."
                    )

        raise AppError(
            "GROQ_SCHEMA_VALIDATION_ERROR",
            f"Groq output failed schema validation after retry: {last_error}",
            status_code=502,
        )

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> str:
        async def _invoke(model_id: str = self.model_name):
            return await self._client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )

        response = await self._call_with_retry(_invoke)
        return (response.choices[0].message.content or "").strip()

    async def stream_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> AsyncIterator[str]:
        models = self._candidate_models()
        last_exc: Optional[Exception] = None
        for model_idx, active_model in enumerate(models):
            yielded = False
            try:
                stream = await asyncio.wait_for(
                    self._client.chat.completions.create(
                        model=active_model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        temperature=temperature,
                        stream=True,
                    ),
                    timeout=self._timeout + 2.0,
                )
                async for chunk in stream:
                    delta = chunk.choices[0].delta.content if chunk.choices else None
                    if delta:
                        yielded = True
                        yield delta
                return
            except Exception as exc:
                last_exc = exc
                is_model_missing = (
                    isinstance(exc, groq.NotFoundError)
                    or "model_not_found" in str(exc).lower()
                    or "decommissioned" in str(exc).lower()
                )
                if not yielded and is_model_missing and model_idx < len(models) - 1:
                    continue
                raise _map_groq_error(exc, active_model) from exc
        raise _map_groq_error(last_exc or RuntimeError("Groq stream failed"), self.model_name)
