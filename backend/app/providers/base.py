from abc import ABC, abstractmethod
from typing import List, Optional, Type, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class TextProvider(ABC):
    @abstractmethod
    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        """Generate structured JSON validated by a Pydantic schema."""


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
