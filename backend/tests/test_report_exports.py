import io
import zipfile
from pathlib import Path

from PIL import Image

from app.services.report_service import build_campaign_pdf, build_campaign_zip


def _sample_campaign() -> dict:
    return {
        "title": "Kora Campaign",
        "brief": {
            "product": {
                "name": "Kora Pour-Over",
                "category": "Homeware",
                "description": "Hand-glazed ceramic coffee dripper.",
                "features": ["Stoneware", "Dishwasher safe"],
                "price": "₹2,400",
                "usp": "Small-batch craftsmanship",
                "website": "https://example.test",
            },
            "audience": {
                "location": "India",
                "age_groups": ["25-34"],
                "interests": ["Coffee"],
                "customer_categories": ["Home baristas"],
            },
            "objective_budget": {
                "objective": "Awareness",
                "budget": 25000,
                "currency": "INR",
                "duration_days": 30,
            },
        },
        "outputs": {
            "report_summary": {
                "executive_summary": "A test campaign.",
                "kpis": ["Click-through rate"],
                "risks_and_mitigations": ["Review product claims."],
            },
            "positioning": "A considered coffee ritual.",
            "personas": [
                {
                    "name": "Aarav",
                    "age_range": "25-34",
                    "occupation": "Designer",
                    "pain_points": ["Limited counter space"],
                    "motivations": ["Craft"],
                    "preferred_channels": ["Instagram"],
                }
            ],
            "persona_strategies": {"Aarav": "Show the product in a daily ritual."},
            "slogans": ["A slower cup, made yours."],
            "descriptions": {
                "short": "A ceramic coffee dripper.",
                "medium": "Hand-glazed stoneware for coffee.",
                "long": "A longer description.",
                "promotional": "Discover the product.",
            },
            "variations": [
                {
                    "angle_name": "Benefit",
                    "headline": "Make room for ritual",
                    "hook": "A thoughtful pour",
                    "body": "Designed for daily coffee.",
                    "cta": "Explore",
                }
            ],
            "social_posts": [
                {
                    "platform": "Instagram",
                    "caption": "A considered cup.",
                    "hashtags": ["#Coffee"],
                    "cta": "Explore",
                }
            ],
            "email": {
                "subject_lines": ["Meet Kora"],
                "preview_text": "A thoughtful pour.",
                "plain_text": "Hello from Kora.",
                "html_body": "<p>Hello from Kora.</p>",
            },
            "whatsapp_drafts": [
                {"label": "Launch", "message": "Meet Kora."}
            ],
            "video_scripts": [
                {
                    "title": "15 second reveal",
                    "duration_target": 15,
                    "hook": "Meet Kora.",
                    "scenes": [
                        {
                            "scene_number": 1,
                            "duration_seconds": 15,
                            "visual": "Product on a table.",
                            "voiceover": "A thoughtful pour.",
                            "on_screen_text": "Meet Kora",
                        }
                    ],
                }
            ],
            "visual_concepts": [
                {
                    "title": "Warm Tabletop",
                    "mood": "Calm",
                    "composition": "Product in morning light",
                    "color_direction": "Parchment and terracotta",
                }
            ],
            "channels": [
                {
                    "channel": "Instagram",
                    "priority": "primary",
                    "rationale": "Visual discovery.",
                    "recommended_format": "Carousel",
                }
            ],
            "calendar_events": [
                {
                    "id": "evt-1",
                    "date": "2026-12-24",
                    "platform": "Instagram",
                    "phase": "Launch",
                    "title": "Launch post",
                    "notes": "Review engagement.",
                }
            ],
            "budget_plan": {
                "total_budget": 25000,
                "currency": "INR",
                "duration_days": 30,
                "daily_average": 833.33,
                "channels": [
                    {
                        "channel": "Instagram",
                        "percentage": 100,
                        "amount": 25000,
                        "estimated_clicks_range": [1000, 2000],
                    }
                ],
                "phases": [
                    {"phase": "Launch", "percentage": 25, "amount": 6250}
                ],
                "estimated_total_clicks_range": [1000, 2000],
                "estimated_reach_range": [18000, 56000],
                "assumptions": "Illustrative CPC estimate.",
            },
            "flagged_claims": [
                {
                    "location": "slogans[0]",
                    "phrase": "best",
                    "reason": "Needs evidence.",
                }
            ],
            "posters": [
                {
                    "id": "campaign-poster",
                    "template_id": "editorial_ivory",
                    "aspect_ratio": "4:5",
                    "headline": "A slower cup, made yours.",
                    "subheadline": "Small-batch craftsmanship",
                    "cta_text": "Explore",
                    "product_offset_x": 0.45,
                    "product_offset_y": 0.42,
                }
            ],
        },
    }


def _make_image(path: Path, color: tuple[int, int, int]) -> None:
    Image.new("RGB", (48, 48), color).save(path, format="PNG")


def test_campaign_pdf_embeds_unicode_font_for_rupee() -> None:
    pdf = build_campaign_pdf(_sample_campaign())

    assert pdf.startswith(b"%PDF")
    assert b"/FontFile2" in pdf


def test_campaign_zip_contains_report_calendar_all_assets_and_posters(tmp_path: Path) -> None:
    product_path = tmp_path / "product.png"
    logo_path = tmp_path / "logo.png"
    _make_image(product_path, (123, 45, 38))
    _make_image(logo_path, (20, 30, 40))
    campaign = _sample_campaign()
    assets = [
        {
            "id": "product-asset",
            "kind": "product_photo",
            "original_filename": "../../product photo.png",
            "storage_path": str(product_path),
        },
        {
            "id": "logo-asset",
            "kind": "logo",
            "original_filename": "brand-logo.png",
            "storage_path": str(logo_path),
        },
    ]

    bundle = build_campaign_zip(campaign, product_path, logo_path, assets)

    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        names = set(archive.namelist())
        assert {
            "report.pdf",
            "campaign_data.json",
            "calendar.csv",
            "calendar.ics",
            "assets/product_photo_product-asset_product_photo.png",
            "assets/logo_logo-asset_brand-logo.png",
            "posters/01_campaign-poster.png",
        }.issubset(names)
        assert archive.read("report.pdf").startswith(b"%PDF")
        with Image.open(io.BytesIO(archive.read("posters/01_campaign-poster.png"))) as poster:
            assert poster.size == (1080, 1350)
