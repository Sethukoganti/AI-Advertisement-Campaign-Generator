import hashlib
import math
from typing import Any, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel

from app.providers.base import EmbeddingProvider, ImageProvider, TextProvider

T = TypeVar("T", bound=BaseModel)


class MockTextProvider(TextProvider):
    """Deterministic zero-key provider returning schema-valid campaign JSON."""

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        sample = _build_mock_for_schema(schema, user_prompt)
        return schema.model_validate(sample)


class MockImageProvider(ImageProvider):
    """Returns None so the free Pillow template compositor handles poster rendering."""

    async def generate_background(
        self,
        prompt: str,
        width: int,
        height: int,
    ) -> Optional[bytes]:
        return None


class MockEmbeddingProvider(EmbeddingProvider):
    """Deterministic 64-dim bag-of-ngrams embedding for offline FAISS testing."""

    _dim = 64

    @property
    def dimension(self) -> int:
        return self._dim

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        vectors: List[List[float]] = []
        for text in texts:
            vec = [0.0] * self._dim
            tokens = [t.strip(".,!?:;\"'()").lower() for t in text.split() if t.strip()]
            if not tokens:
                vec[0] = 1.0
                vectors.append(vec)
                continue
            for tok in tokens:
                digest = hashlib.sha256(tok.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:2], "big") % self._dim
                sign = 1.0 if digest[2] % 2 == 0 else -1.0
                vec[idx] += sign
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


def _build_mock_for_schema(schema: Type[BaseModel], context: str) -> Dict[str, Any]:
    """Build minimal valid data for any Pydantic model using field defaults/annotations."""
    data: Dict[str, Any] = {}
    for name, field in schema.model_fields.items():
        if not field.is_required():
            continue
        ann = field.annotation
        if ann is str:
            data[name] = f"Atelier sample {name}"
        elif ann is int:
            data[name] = 1
        elif ann is float:
            data[name] = 1.0
        elif ann is bool:
            data[name] = False
        else:
            data[name] = []
    return data
