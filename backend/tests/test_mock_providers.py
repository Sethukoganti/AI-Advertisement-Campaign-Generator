import pytest
from pydantic import BaseModel

from app.providers.factory import (
    get_embedding_provider,
    get_image_provider,
    get_text_provider,
)


class _SampleOut(BaseModel):
    headline: str
    score: int


@pytest.mark.asyncio
async def test_mock_providers_zero_keys() -> None:
    text_p = get_text_provider()
    out = await text_p.generate_structured("sys", "user", _SampleOut)
    assert isinstance(out, _SampleOut)
    assert out.headline

    img_p = get_image_provider()
    bg = await img_p.generate_background("minimalist studio", 1080, 1080)
    assert bg is None

    emb_p = get_embedding_provider()
    vecs = await emb_p.embed_texts(["artisan ceramic mug", "artisan ceramic mug"])
    assert len(vecs) == 2
    assert len(vecs[0]) == emb_p.dimension
    assert vecs[0] == vecs[1]
