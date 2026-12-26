import io
import zipfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from httpx import AsyncClient
from PIL import Image

from app.core.errors import AppError
from app.providers.factory import get_image_provider_status, resolve_poster_image_provider
from app.providers.gemini_provider import GeminiImageProvider, _map_gemini_image_error
from app.providers.huggingface_provider import HuggingFaceImageProvider, _map_huggingface_error
from app.services.poster_compositor import render_poster_png
from app.services.report_service import build_campaign_zip


def _make_png_bytes(size=(64, 64), color=(123, 45, 38)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.asyncio
async def test_poster_generate_image_mock_mode_and_render(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "poster-ai@example.com", "password": "Password123!", "full_name": "Poster Tester"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    camp_res = await client.post(
        "/api/v1/campaigns/",
        headers=headers,
        json={
            "brief": {
                "product": {
                    "name": "Terracotta Kettle",
                    "category": "Kitchen",
                    "description": "Hand-thrown stoneware kettle for slow brewing.",
                    "usp": "Retains warmth evenly",
                },
                "audience": {"age_groups": ["25-34"], "location": "India"},
                "objective_budget": {"objective": "Product Launch", "budget": 20000},
                "tone_language": {"tone": "professional", "language": "English"},
            }
        },
    )
    assert camp_res.status_code == 201
    campaign_id = camp_res.json()["id"]

    status_res = await client.get("/api/v1/assets/ai/status", headers=headers)
    assert status_res.status_code == 200
    assert status_res.json()["is_mock"] is True

    # Generate via dedicated /api/v1/generate/campaigns/{campaign_id}/image route
    gen_res = await client.post(
        f"/api/v1/generate/campaigns/{campaign_id}/image",
        headers=headers,
        json={
            "prompt": "Warm editorial studio backdrop for terracotta kettle",
            "style": "editorial_studio",
            "aspect_ratio": "4:5",
            "reference_asset_ids": [],
        },
    )
    assert gen_res.status_code == 201
    asset = gen_res.json()
    assert asset["kind"] == "ai_bg"
    assert asset["is_mock"] is True
    assert asset["provider"] == "mock"
    assert asset["aspect_ratio"] == "4:5"

    # Legacy alias /api/v1/assets/posters/generate-image still works
    alias_res = await client.post(
        "/api/v1/assets/posters/generate-image",
        headers=headers,
        json={
            "campaign_id": campaign_id,
            "prompt": "Minimalist studio backdrop",
            "style": "minimalist_plinth",
            "aspect_ratio": "1:1",
            "reference_asset_ids": [],
        },
    )
    assert alias_res.status_code == 201

    # File endpoint serves the generated image
    file_res = await client.get(asset["url"], headers=headers)
    assert file_res.status_code == 200
    assert file_res.headers["content-type"].startswith("image/")

    # Listed under campaign generated images
    list_res = await client.get(f"/api/v1/assets/campaign/{campaign_id}/generated", headers=headers)
    assert list_res.status_code == 200
    assert any(a["id"] == asset["id"] for a in list_res.json())

    # Poster render accepts background_asset_id
    render_res = await client.post(
        "/api/v1/assets/posters/render",
        headers=headers,
        json={
            "template_id": "editorial_ivory",
            "aspect_ratio": "4:5",
            "headline": "Brew Slower, Live Better",
            "subheadline": "Retains warmth evenly",
            "cta_text": "Shop Now",
            "background_asset_id": asset["id"],
            "show_product_overlay": False,
        },
    )
    assert render_res.status_code == 200
    assert render_res.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(render_res.content)) as out_img:
        assert out_img.size == (1080, 1350)

    # Another user cannot access or generate against this campaign
    other = await client.post(
        "/api/v1/auth/register",
        json={"email": "other-poster@example.com", "password": "Password123!", "full_name": "Other User"},
    )
    other_headers = {"Authorization": f"Bearer {other.json()['access_token']}"}
    forbidden = await client.post(
        "/api/v1/assets/posters/generate-image",
        headers=other_headers,
        json={"campaign_id": campaign_id, "prompt": "Unauthorized test"},
    )
    assert forbidden.status_code == 404


def test_render_poster_with_background_and_product(tmp_path) -> None:
    bg_path = tmp_path / "bg.png"
    prod_path = tmp_path / "prod.png"
    bg_path.write_bytes(_make_png_bytes((200, 200), (30, 30, 40)))
    prod_path.write_bytes(_make_png_bytes((80, 80), (200, 120, 60)))

    png = render_poster_png(
        template_id="charcoal_gold",
        aspect_ratio="1:1",
        headline="A Very Long Headline That Wraps Cleanly Across Lines",
        subheadline="Crafted for everyday calm",
        cta_text="Explore Now",
        product_image_path=prod_path,
        background_image_path=bg_path,
        show_product_overlay=True,
    )
    with Image.open(io.BytesIO(png)) as img:
        assert img.size == (1080, 1080)


def test_zip_includes_ai_background_asset(tmp_path) -> None:
    bg_path = tmp_path / "ai_bg.png"
    bg_path.write_bytes(_make_png_bytes((120, 120), (80, 60, 50)))
    campaign = {
        "title": "AI BG Test",
        "brief": {"product": {"name": "Lamp", "category": "Lighting", "usp": "Warm glow"}},
        "outputs": {
            "posters": [
                {
                    "id": "poster-studio-main",
                    "template_id": "editorial_ivory",
                    "aspect_ratio": "1:1",
                    "headline": "Light Up",
                    "background_asset_id": "ai123",
                    "image_source": "ai_generated",
                    "show_product_overlay": False,
                }
            ]
        },
    }
    assets = [
        {
            "id": "ai123",
            "kind": "ai_bg",
            "original_filename": "ai-poster-1x1.png",
            "storage_path": str(bg_path),
        }
    ]
    bundle = build_campaign_zip(campaign, None, None, assets)
    with zipfile.ZipFile(io.BytesIO(bundle)) as zf:
        names = set(zf.namelist())
        assert "assets/ai_bg_ai123_ai-poster-1x1.png" in names
        assert "posters/01_poster-studio-main.png" in names


@pytest.mark.asyncio
async def test_gemini_image_provider_uses_generate_content_for_gemini_model() -> None:
    sample_png = _make_png_bytes((64, 64), (100, 150, 200))
    mock_part = SimpleNamespace(inline_data=SimpleNamespace(data=sample_png, mime_type="image/png"))
    mock_response = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[mock_part]))])

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response

    fake_settings = SimpleNamespace(
        gemini_api_key="test-key",
        gemini_image_model="gemini-2.5-flash-image",
    )
    with (
        patch("app.providers.gemini_provider.get_settings", return_value=fake_settings),
        patch("app.providers.gemini_provider.genai.Client", return_value=mock_client),
    ):
        provider = GeminiImageProvider()
        result = await provider.generate_background(
            "Studio shot",
            1080,
            1350,
            aspect_ratio="4:5",
            style="editorial studio",
            reference_images=[sample_png],
        )

    assert result == sample_png
    mock_client.models.generate_content.assert_called_once()
    mock_client.models.generate_images.assert_not_called()


def test_map_gemini_image_errors() -> None:
    err_billing = _map_gemini_image_error(RuntimeError("403 billing required for this model"), "gemini-2.5-flash-image")
    assert isinstance(err_billing, AppError)
    assert err_billing.code == "GEMINI_BILLING_ERROR"
    assert err_billing.status_code == 403

    err_rate = _map_gemini_image_error(RuntimeError("429 RESOURCE_EXHAUSTED quota exceeded"), "gemini-2.5-flash-image")
    assert err_rate.code == "GEMINI_RATE_LIMIT"
    assert err_rate.status_code == 429

    err_auth = _map_gemini_image_error(RuntimeError("401 API key invalid"), "gemini-2.5-flash-image")
    assert err_auth.code == "GEMINI_AUTH_ERROR"
    assert err_auth.status_code == 401


@pytest.mark.asyncio
async def test_huggingface_image_provider_text_to_image_and_dims() -> None:
    sample_img = Image.new("RGB", (832, 1024), (180, 140, 110))
    mock_client = MagicMock()
    mock_client.text_to_image.return_value = sample_img

    fake_settings = SimpleNamespace(
        hf_token="hf_test_token",
        hf_image_model="black-forest-labs/FLUX.1-schnell",
    )
    with (
        patch("app.providers.huggingface_provider.get_settings", return_value=fake_settings),
        patch("huggingface_hub.InferenceClient", return_value=mock_client),
    ):
        provider = HuggingFaceImageProvider()
        result = await provider.generate_background(
            "Ceramic vase on travertine plinth",
            1080,
            1350,
            aspect_ratio="4:5",
            style="editorial studio",
        )

    assert result is not None
    with Image.open(io.BytesIO(result)) as decoded:
        assert decoded.size == (832, 1024)
    mock_client.text_to_image.assert_called_once()
    call_kwargs = mock_client.text_to_image.call_args.kwargs
    assert call_kwargs["model"] == "black-forest-labs/FLUX.1-schnell"
    assert call_kwargs["width"] == 832
    assert call_kwargs["height"] == 1024


def test_map_huggingface_errors_and_factory_status() -> None:
    assert _map_huggingface_error(RuntimeError("401 unauthorized"), "FLUX.1-schnell").code == "HF_AUTH_ERROR"
    assert _map_huggingface_error(RuntimeError("402 payment required credits"), "FLUX.1-schnell").code == "HF_CREDITS_EXHAUSTED"
    assert _map_huggingface_error(RuntimeError("403 gated repo"), "FLUX.1-schnell").code == "HF_ACCESS_DENIED"
    assert _map_huggingface_error(RuntimeError("429 too many requests"), "FLUX.1-schnell").code == "HF_RATE_LIMIT"
    assert _map_huggingface_error(RuntimeError("404 model not found"), "FLUX.1-schnell").code == "HF_MODEL_ERROR"

    missing_token = SimpleNamespace(
        image_provider="huggingface",
        hf_token="",
        hf_image_model="black-forest-labs/FLUX.1-schnell",
        gemini_api_key="",
        gemini_image_model="",
    )
    with patch("app.providers.factory.get_settings", return_value=missing_token):
        status = get_image_provider_status()
        assert status["provider"] == "huggingface"
        assert status["configured"] is False
        assert status["missing_key"] is True
        assert status["supports_reference_images"] is False
        with pytest.raises(AppError) as exc_info:
            resolve_poster_image_provider()
        assert exc_info.value.code == "HF_TOKEN_MISSING"
