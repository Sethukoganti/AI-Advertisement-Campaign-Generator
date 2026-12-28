import asyncio
import hashlib
import json
from typing import AsyncIterator, Dict, List, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.errors import AppError
from app.providers.base import EmbeddingProvider, ImageProvider, TextProvider

T = TypeVar("T", bound=BaseModel)

_response_cache: Dict[str, str] = {}


async def _with_backoff(fn, retries: int = 3):
    delay = 1.0
    for attempt in range(retries):
        try:
            return await asyncio.to_thread(fn)
        except Exception as exc:
            msg = str(exc).lower()
            is_rate_limit = "429" in msg or "rate" in msg or "resource_exhausted" in msg
            if attempt == retries - 1 or not is_rate_limit:
                raise
            await asyncio.sleep(delay)
            delay *= 2.0


class GeminiTextProvider(TextProvider):
    provider_name = "gemini"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.gemini_api_key:
            raise AppError(
                "GEMINI_KEY_MISSING",
                "GEMINI_API_KEY is not configured. Add it to backend/.env or switch TEXT_PROVIDER.",
                status_code=400,
            )
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_text_model
        self.model_name = self._model

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        cache_key = hashlib.sha256(
            f"{self._model}:{schema.__name__}:{system_prompt}:{user_prompt}".encode("utf-8")
        ).hexdigest()
        if cache_key in _response_cache:
            return schema.model_validate_json(_response_cache[cache_key])

        prompt_text = user_prompt
        last_error: Optional[Exception] = None

        for attempt in range(2):
            def _call():
                try:
                    return self._client.models.generate_content(
                        model=self._model,
                        contents=prompt_text,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            response_mime_type="application/json",
                            response_schema=schema,
                            temperature=0.6,
                        ),
                    )
                except Exception:
                    schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
                    return self._client.models.generate_content(
                        model=self._model,
                        contents=prompt_text,
                        config=types.GenerateContentConfig(
                            system_instruction=(
                                f"{system_prompt}\n\n"
                                "Respond with a single valid JSON object matching this JSON Schema exactly:\n"
                                f"{schema_json}"
                            ),
                            response_mime_type="application/json",
                            temperature=0.6,
                        ),
                    )

            response = await _with_backoff(_call)
            raw_json = response.text or "{}"
            try:
                parsed = schema.model_validate_json(raw_json)
                _response_cache[cache_key] = parsed.model_dump_json()
                return parsed
            except (ValidationError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt == 0:
                    prompt_text = (
                        f"{user_prompt}\n\nPrevious JSON failed schema validation with error:\n"
                        f"{exc}\nFix the JSON to strictly match the schema."
                    )

        raise RuntimeError(f"LLM output failed validation after retry: {last_error}")

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> str:
        def _call():
            return self._client.models.generate_content(
                model=self._model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                ),
            )

        response = await _with_backoff(_call)
        return (response.text or "").strip()

    async def stream_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> AsyncIterator[str]:
        def _stream():
            return self._client.models.generate_content_stream(
                model=self._model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                ),
            )

        stream = await asyncio.to_thread(_stream)
        for chunk in stream:
            text = getattr(chunk, "text", None)
            if text:
                yield text
                await asyncio.sleep(0)


def _map_gemini_image_error(exc: Exception, model: str) -> AppError:
    raw = str(exc)
    lower = raw.lower()
    if "api_key" in lower or "api key" in lower or "unauthenticated" in lower or "401" in lower:
        return AppError(
            "GEMINI_AUTH_ERROR",
            "Gemini API key is missing or invalid. Check GEMINI_API_KEY in backend/.env.",
            status_code=401,
        )
    if (
        "billing" in lower
        or "billed" in lower
        or "permission_denied" in lower
        or "403" in lower
        or "free tier" in lower
    ):
        return AppError(
            "GEMINI_BILLING_ERROR",
            "Gemini image generation is restricted for this API key or billing account. "
            "Enable billing or verify image-model access in Google AI Studio.",
            status_code=403,
        )
    if "429" in lower or "resource_exhausted" in lower or "quota" in lower or "rate" in lower:
        return AppError(
            "GEMINI_RATE_LIMIT",
            "Gemini image generation rate limit or quota exceeded. Please wait a moment and try again.",
            status_code=429,
        )
    if "not found" in lower or "404" in lower or "not supported" in lower:
        return AppError(
            "GEMINI_MODEL_ERROR",
            f"Configured Gemini image model '{model}' is unavailable or does not support image generation.",
            status_code=400,
        )
    if "safety" in lower or "blocked" in lower or "prohibited" in lower:
        return AppError(
            "GEMINI_SAFETY_BLOCK",
            "The prompt was blocked by Gemini safety filters. Adjust the prompt wording and try again.",
            status_code=400,
        )
    return AppError(
        "GEMINI_IMAGE_ERROR",
        f"Gemini image generation failed: {raw[:240]}",
        status_code=502,
    )


def _infer_image_mime(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/jpeg"


def _aspect_from_dims(width: int, height: int) -> str:
    if width <= 0 or height <= 0:
        return "1:1"
    ratio = width / height
    candidates = {
        "1:1": 1.0,
        "4:5": 0.8,
        "9:16": 9.0 / 16.0,
        "16:9": 16.0 / 9.0,
    }
    return min(candidates, key=lambda key: abs(candidates[key] - ratio))


class GeminiImageProvider(ImageProvider):
    def __init__(self) -> None:
        settings = get_settings()
        if not settings.gemini_api_key:
            raise AppError(
                "GEMINI_KEY_MISSING",
                "GEMINI_API_KEY is not configured. Add it to backend/.env or switch IMAGE_PROVIDER=mock.",
                status_code=400,
            )
        if not settings.gemini_image_model:
            raise AppError(
                "GEMINI_MODEL_MISSING",
                "GEMINI_IMAGE_MODEL is not configured. Set GEMINI_IMAGE_MODEL=gemini-2.5-flash-image in backend/.env.",
                status_code=400,
            )
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_image_model

    async def generate_background(
        self,
        prompt: str,
        width: int,
        height: int,
        *,
        aspect_ratio: Optional[str] = None,
        style: Optional[str] = None,
        reference_images: Optional[List[bytes]] = None,
    ) -> Optional[bytes]:
        if not self._model:
            raise AppError(
                "GEMINI_MODEL_MISSING",
                "GEMINI_IMAGE_MODEL is not configured.",
                status_code=400,
            )

        target_ratio = aspect_ratio or _aspect_from_dims(width, height)
        full_prompt = prompt.strip()
        if style:
            full_prompt = f"{full_prompt}\nVisual style: {style}."

        is_imagen_model = self._model.lower().startswith("imagen")

        try:
            if is_imagen_model:
                def _call_imagen():
                    return self._client.models.generate_images(
                        model=self._model,
                        prompt=full_prompt,
                        config=types.GenerateImagesConfig(
                            number_of_images=1,
                            aspect_ratio=target_ratio,
                        ),
                    )

                res = await _with_backoff(_call_imagen, retries=2)
                if res.generated_images and res.generated_images[0].image:
                    return res.generated_images[0].image.image_bytes
                raise AppError(
                    "GEMINI_EMPTY_IMAGE",
                    "Gemini did not return an image for this prompt. Try refining your description.",
                    status_code=502,
                )

            contents: list = []
            if reference_images:
                for img_bytes in reference_images[:3]:
                    contents.append(
                        types.Part.from_bytes(
                            data=img_bytes,
                            mime_type=_infer_image_mime(img_bytes),
                        )
                    )
                full_prompt = (
                    f"{full_prompt}\n\nUse the attached product photograph(s) as exact visual reference, "
                    "preserving product shape, colors, packaging, and proportions. Do not invent illegible text."
                )
            contents.append(full_prompt)

            def _call_gemini_image():
                return self._client.models.generate_content(
                    model=self._model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE"],
                        image_config=types.ImageConfig(aspect_ratio=target_ratio),
                    ),
                )

            res = await _with_backoff(_call_gemini_image, retries=2)
            for candidate in getattr(res, "candidates", None) or []:
                content = getattr(candidate, "content", None)
                for part in getattr(content, "parts", None) or []:
                    inline = getattr(part, "inline_data", None)
                    if inline and getattr(inline, "data", None):
                        return bytes(inline.data)

            raise AppError(
                "GEMINI_EMPTY_IMAGE",
                "Gemini responded without image data. Check prompt wording and model availability.",
                status_code=502,
            )
        except AppError:
            raise
        except Exception as exc:
            raise _map_gemini_image_error(exc, self._model) from exc


class GeminiEmbeddingProvider(EmbeddingProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_embedding_model
        self._dim = 768

    @property
    def dimension(self) -> int:
        return self._dim

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        def _call():
            return self._client.models.embed_content(
                model=self._model,
                contents=texts,
            )

        res = await _with_backoff(_call)
        vectors = [list(e.values) for e in res.embeddings]
        if vectors:
            self._dim = len(vectors[0])
        return vectors
