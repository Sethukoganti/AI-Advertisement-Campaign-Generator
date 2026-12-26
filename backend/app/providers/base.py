from abc import ABC, abstractmethod
from typing import AsyncIterator, List, Optional, Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class TextProvider(ABC):
    provider_name: str = "unknown"
    model_name: str = "unknown"

    @abstractmethod
    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        """Generate structured JSON validated by a Pydantic schema."""

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> str:
        """Generate free-form text response."""
        raise NotImplementedError

    async def stream_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> AsyncIterator[str]:
        """Stream text chunks asynchronously."""
        text = await self.generate_text(system_prompt, user_prompt, temperature=temperature)
        yield text


class ImageProvider(ABC):
    @abstractmethod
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
        """Return background PNG/JPEG bytes, or None to use template compositor."""


class EmbeddingProvider(ABC):
    @property
    @abstractmethod
    def dimension(self) -> int:
        """Vector dimension returned by embed_texts."""

    @abstractmethod
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of strings into unit-norm or raw float vectors."""
