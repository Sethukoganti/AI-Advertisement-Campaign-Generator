import asyncio
import hashlib
import json
from typing import Dict, List, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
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
    def __init__(self) -> None:
        settings = get_settings()
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_text_model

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


class GeminiImageProvider(ImageProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_image_model

    async def generate_background(
        self,
        prompt: str,
        width: int,
        height: int,
    ) -> Optional[bytes]:
        if not self._model:
            return None

        def _call():
            return self._client.models.generate_images(
                model=self._model,
                prompt=prompt,
                config=types.GenerateImagesConfig(number_of_images=1),
            )

        res = await _with_backoff(_call)
        if res.generated_images:
            return res.generated_images[0].image.image_bytes
        return None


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
