import asyncio
import io
from typing import Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.core.errors import AppError
from app.providers.base import ImageProvider

# Standard FLUX/SD-friendly dimensions (multiples of 64) for each supported aspect ratio
ASPECT_DIMENSIONS: Dict[str, Tuple[int, int]] = {
    "1:1": (1024, 1024),
    "4:5": (832, 1024),
    "9:16": (576, 1024),
    "16:9": (1024, 576),
}


def _resolve_dimensions(width: int, height: int, aspect_ratio: Optional[str]) -> Tuple[int, int]:
    if aspect_ratio and aspect_ratio in ASPECT_DIMENSIONS:
        return ASPECT_DIMENSIONS[aspect_ratio]
    if width <= 0 or height <= 0:
        return (1024, 1024)
    scale = min(1.0, 1024.0 / max(width, height))
    rw = max(256, int(round((width * scale) / 64.0)) * 64)
    rh = max(256, int(round((height * scale) / 64.0)) * 64)
    return (rw, rh)


def _map_huggingface_error(exc: Exception, model: str) -> AppError:
    raw = str(exc)
    lower = raw.lower()
    if "401" in lower or "unauthorized" in lower or "invalid token" in lower or "bad credentials" in lower:
        return AppError(
            "HF_AUTH_ERROR",
            "Hugging Face token is invalid or unauthorized. Check HF_TOKEN in backend/.env.",
            status_code=401,
        )
    if (
        "402" in lower
        or "payment required" in lower
        or "credits" in lower
        or "insufficient" in lower
        or "exceeded your monthly" in lower
    ):
        return AppError(
            "HF_CREDITS_EXHAUSTED",
            "Hugging Face inference credits are exhausted for this account. "
            "Top up credits or switch IMAGE_PROVIDER in backend/.env.",
            status_code=402,
        )
    if "403" in lower or "forbidden" in lower or "gated" in lower or "access" in lower:
        return AppError(
            "HF_ACCESS_DENIED",
            f"Access to Hugging Face model '{model}' was denied. Accept the model license or verify HF_TOKEN permissions.",
            status_code=403,
        )
    if "429" in lower or "rate limit" in lower or "too many requests" in lower or "quota" in lower:
        return AppError(
            "HF_RATE_LIMIT",
            "Hugging Face rate limit exceeded. Please wait a moment and try again.",
            status_code=429,
        )
    if "404" in lower or "not found" in lower or "not supported" in lower or "model_not_found" in lower:
        return AppError(
            "HF_MODEL_ERROR",
            f"Hugging Face model '{model}' is unavailable or does not support text-to-image inference.",
            status_code=400,
        )
    if "503" in lower or "loading" in lower or "timeout" in lower or "timed out" in lower:
        return AppError(
            "HF_SERVICE_UNAVAILABLE",
            f"Hugging Face inference endpoint for '{model}' is temporarily unavailable or still loading. Please retry shortly.",
            status_code=503,
        )
    return AppError(
        "HF_IMAGE_ERROR",
        f"Hugging Face image generation failed: {raw[:240]}",
        status_code=502,
    )


class HuggingFaceImageProvider(ImageProvider):
    """Generates images via huggingface_hub.InferenceClient text-to-image inference."""

    supports_reference_images = False

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.hf_token:
            raise AppError(
                "HF_TOKEN_MISSING",
                "HF_TOKEN is not configured. Add it to backend/.env or switch IMAGE_PROVIDER=mock.",
                status_code=400,
            )
        if not settings.hf_image_model:
            raise AppError(
                "HF_MODEL_MISSING",
                "HF_IMAGE_MODEL is not configured. Set HF_IMAGE_MODEL=black-forest-labs/FLUX.1-schnell in backend/.env.",
                status_code=400,
            )
        from huggingface_hub import InferenceClient

        self._client = InferenceClient(token=settings.hf_token)
        self._model = settings.hf_image_model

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
        _ = reference_images  # text-to-image models such as FLUX.1-schnell do not accept reference image inputs
        target_w, target_h = _resolve_dimensions(width, height, aspect_ratio)
        full_prompt = prompt.strip()
        if style:
            full_prompt = f"{full_prompt}\nVisual style: {style}."

        def _call():
            return self._client.text_to_image(
                full_prompt,
                model=self._model,
                width=target_w,
                height=target_h,
            )

        last_exc: Optional[Exception] = None
        delay = 1.5
        for attempt in range(2):
            try:
                image = await asyncio.to_thread(_call)
                if image is None:
                    raise AppError(
                        "HF_EMPTY_IMAGE",
                        "Hugging Face returned no image data for this prompt.",
                        status_code=502,
                    )
                if isinstance(image, (bytes, bytearray)):
                    return bytes(image)
                buf = io.BytesIO()
                image.save(buf, format="PNG")
                return buf.getvalue()
            except AppError:
                raise
            except Exception as exc:
                last_exc = exc
                lower = str(exc).lower()
                is_retryable = "429" in lower or "rate limit" in lower or "503" in lower
                if attempt == 0 and is_retryable:
                    await asyncio.sleep(delay)
                    delay *= 2.0
                    continue
                raise _map_huggingface_error(exc, self._model) from exc

        if last_exc:
            raise _map_huggingface_error(last_exc, self._model) from last_exc
        return None
