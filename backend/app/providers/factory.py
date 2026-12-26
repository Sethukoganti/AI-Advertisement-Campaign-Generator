from app.core.config import get_settings
from app.core.errors import AppError
from app.providers.base import EmbeddingProvider, ImageProvider, TextProvider
from app.providers.mock_provider import (
    MockEmbeddingProvider,
    MockImageProvider,
    MockTextProvider,
)


def get_text_provider() -> TextProvider:
    settings = get_settings()
    if settings.text_provider == "gemini" and settings.gemini_api_key:
        from app.providers.gemini_provider import GeminiTextProvider
        return GeminiTextProvider()
    return MockTextProvider()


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
