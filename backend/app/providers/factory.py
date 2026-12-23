from app.core.config import get_settings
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
    if settings.image_provider == "gemini" and settings.gemini_api_key and settings.gemini_image_model:
        from app.providers.gemini_provider import GeminiImageProvider
        return GeminiImageProvider()
    return MockImageProvider()


def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    if settings.embedding_provider == "gemini" and settings.gemini_api_key:
        from app.providers.gemini_provider import GeminiEmbeddingProvider
        return GeminiEmbeddingProvider()
    return MockEmbeddingProvider()
