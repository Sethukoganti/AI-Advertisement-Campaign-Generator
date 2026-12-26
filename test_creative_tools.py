import io
from unittest.mock import MagicMock, patch

import pytest
from PIL import Image


async def _register_and_auth(client, email: str = "creative@example.com") -> dict:
    res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Creative Tester"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _make_png_bytes(color=(180, 90, 60, 255), size=(120, 120)) -> bytes:
    img = Image.new("RGBA", size, color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.asyncio
async def test_background_removal_transparent_and_custom_color(client) -> None:
    headers = await _register_and_auth(client, "bg@example.com")
    sample_png = _make_png_bytes()

    # Fake rembg output: center square opaque, border transparent
    fg = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
    for x in range(30, 90):
        for y in range(30, 90):
            fg.putpixel((x, y), (200, 100, 50, 255))
    fg_buf = io.BytesIO()
    fg.save(fg_buf, format="PNG")
    fg_bytes = fg_buf.getvalue()

    with (
        patch("rembg.new_session", return_value=MagicMock()),
        patch("rembg.remove", return_value=fg_bytes),
    ):
        res = await client.post(
            "/api/v1/assets/remove-background",
            files={"file": ("product.png", sample_png, "image/png")},
            data={"background_color": "transparent"},
            headers=headers,
        )
        assert res.status_code == 201
        data = res.json()
        assert data["kind"] == "bg_removed"
        assert data["mime_type"] == "image/png"

        # Download and verify transparency
        dl = await client.get(data["url"], headers=headers)
        assert dl.status_code == 200
        out_img = Image.open(io.BytesIO(dl.content))
        assert out_img.mode == "RGBA"
        assert out_img.getpixel((0, 0))[3] == 0
        assert out_img.getpixel((60, 60))[3] == 255

        # Custom color background
        res_white = await client.post(
            "/api/v1/assets/remove-background",
            files={"file": ("product.png", sample_png, "image/png")},
            data={"background_color": "#FFFFFF"},
            headers=headers,
        )
        assert res_white.status_code == 201
        dl_white = await client.get(res_white.json()["url"], headers=headers)
        out_white = Image.open(io.BytesIO(dl_white.content))
        assert out_white.getpixel((0, 0))[:3] == (255, 255, 255)


@pytest.mark.asyncio
async def test_qr_code_generation_readability_and_poster_render(client) -> None:
    headers = await _register_and_auth(client, "qr@example.com")

    res = await client.post(
        "/api/v1/assets/qr-code",
        json={
            "content_type": "tracking_url",
            "content": "https://atelier.example.com/shop",
            "foreground_color": "#1C1A17",
            "background_color": "#FFFFFF",
            "size": 320,
            "utm_source": "poster",
            "utm_medium": "print",
            "utm_campaign": "diwali",
        },
        headers=headers,
    )
    assert res.status_code == 201
    body = res.json()
    assert "utm_source=poster" in body["payload"]
    assert "<svg" in body["svg_data"]
    assert body["readability"]["scannable"] is True
    assert body["readability"]["contrast_ratio"] > 10.0

    qr_id = body["asset"]["id"]
    render_res = await client.post(
        "/api/v1/assets/posters/render",
        json={
            "template_id": "editorial_ivory",
            "aspect_ratio": "1:1",
            "headline": "Scan to Shop",
            "subheadline": "Limited Edition",
            "cta_text": "Order Now",
            "qr_asset_id": qr_id,
        },
        headers=headers,
    )
    assert render_res.status_code == 200
    assert render_res.headers["content-type"] == "image/png"


@pytest.mark.asyncio
async def test_voiceover_voices_generation_and_download(client) -> None:
    headers = await _register_and_auth(client, "voice@example.com")

    voices_res = await client.get("/api/v1/assets/voiceover/voices", headers=headers)
    assert voices_res.status_code == 200
    assert len(voices_res.json()["voices"]) >= 20

    bad_voice = await client.post(
        "/api/v1/assets/voiceover",
        json={"text": "Hello world", "voice": "nonexistent-voice"},
        headers=headers,
    )
    assert bad_voice.status_code == 400
    assert bad_voice.json()["error"]["code"] == "UNSUPPORTED_VOICE"

    class _FakeCommunicate:
        def __init__(self, *args, **kwargs):
            pass

        async def stream(self):
            yield {"type": "audio", "data": b"ID3\x04\x00\x00\x00\x00\x00\x00FAKE_MP3_FRAMES"}

    with patch("app.services.voiceover_service.edge_tts.Communicate", _FakeCommunicate):
        gen_res = await client.post(
            "/api/v1/assets/voiceover",
            json={
                "text": "Discover Atelier handcrafted brassware today.",
                "voice": "en-IN-NeerjaNeural",
                "speed_pct": 10,
                "pitch_hz": 2,
                "audio_format": "mp3",
            },
            headers=headers,
        )
    assert gen_res.status_code == 201
    asset = gen_res.json()
    assert asset["kind"] == "voiceover"
    assert asset["mime_type"] == "audio/mpeg"
    assert asset["duration_seconds"] > 0

    dl = await client.get(asset["url"], headers=headers)
    assert dl.status_code == 200
    assert dl.content.startswith(b"ID3")

