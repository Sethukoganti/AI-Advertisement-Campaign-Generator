import pytest
from pydantic import ValidationError

from app.schemas.generation import SocialPost, VideoScript


def test_social_post_rejects_text_over_platform_limit() -> None:
    with pytest.raises(ValidationError, match="X post exceeds"):
        SocialPost(
            id="x-1",
            platform="X",
            caption="x" * 275,
            hashtags=["#long"],
            cta="Explore",
        )


@pytest.mark.parametrize(
    ("target", "durations"),
    [(15, [5, 6, 4]), (30, [8, 14, 8]), (60, [15, 30, 15])],
)
def test_video_script_accepts_scene_durations_that_match_target(
    target: int, durations: list[int]
) -> None:
    VideoScript(
        duration_target=target,
        title="Campaign script",
        hook="Meet the product",
        scenes=[
            {
                "scene_number": index,
                "duration_seconds": duration,
                "visual": "Product on a table",
                "voiceover": "A considered everyday object.",
                "on_screen_text": "Explore",
            }
            for index, duration in enumerate(durations, start=1)
        ],
    )


def test_video_script_rejects_scene_duration_mismatch() -> None:
    with pytest.raises(ValidationError, match="expected 15s"):
        VideoScript(
            duration_target=15,
            title="Campaign script",
            hook="Meet the product",
            scenes=[
                {
                    "scene_number": 1,
                    "duration_seconds": 5,
                    "visual": "Product on a table",
                    "voiceover": "A considered everyday object.",
                    "on_screen_text": "Explore",
                },
                {
                    "scene_number": 2,
                    "duration_seconds": 5,
                    "visual": "Product in use",
                    "voiceover": "Made for daily use.",
                    "on_screen_text": "Meet the product",
                },
            ],
        )
