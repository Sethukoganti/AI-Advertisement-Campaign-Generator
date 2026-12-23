import hashlib
import math
import re
from typing import Any, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel

from app.providers.base import EmbeddingProvider, ImageProvider, TextProvider
from app.schemas.generation import CopyOutput, ReportSummaryOutput, StrategyOutput

T = TypeVar("T", bound=BaseModel)


class MockTextProvider(TextProvider):
    """Deterministic zero-key provider returning rich, schema-valid campaign JSON."""

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
    ) -> T:
        product_name = _extract_tag(user_prompt, "product_name") or "Atelier Featured Product"
        category = _extract_tag(user_prompt, "category") or "Consumer Goods"
        tone = _extract_tag(user_prompt, "tone") or "professional"
        usp = _extract_tag(user_prompt, "usp") or "Thoughtful everyday craftsmanship"
        location = _extract_tag(user_prompt, "location") or "India"

        if schema is StrategyOutput:
            return schema.model_validate(
                {
                    "positioning": (
                        f"Position {product_name} as a refined {category.lower()} essential "
                        f"built around {usp.lower()}, tailored for {location} buyers in a {tone} voice."
                    ),
                    "personas": [
                        {
                            "name": "Aarav — The Intentional Buyer",
                            "age_range": "25–34",
                            "occupation": "Product Designer / Urban Professional",
                            "pain_points": [
                                "Tired of generic mass-market alternatives",
                                "Wants clear proof of quality before purchasing",
                            ],
                            "motivations": ["Craftsmanship", "Long-term value", "Aesthetic fit"],
                            "preferred_channels": ["Instagram", "LinkedIn"],
                        },
                        {
                            "name": "Meera — The Practical Curator",
                            "age_range": "35–44",
                            "occupation": "Small Business Owner",
                            "pain_points": [
                                "Short on time to compare dozens of options",
                                "Values transparent pricing and reliable support",
                            ],
                            "motivations": ["Dependability", "Word-of-mouth trust"],
                            "preferred_channels": ["WhatsApp", "Email", "Facebook"],
                        },
                    ],
                    "persona_strategies": {
                        "Aarav — The Intentional Buyer": (
                            f"Lead with tactile product photography and behind-the-scenes craft stories for {product_name}."
                        ),
                        "Meera — The Practical Curator": (
                            f"Focus on clear utility, transparent pricing, and direct WhatsApp/Email follow-ups."
                        ),
                    },
                    "channels": [
                        {
                            "channel": "Instagram",
                            "priority": "primary",
                            "rationale": f"High visual discovery fit for {category} among 25–34 audiences.",
                            "recommended_format": "4:5 Carousel + 15s Reel",
                        },
                        {
                            "channel": "WhatsApp",
                            "priority": "primary",
                            "rationale": f"Direct high-intent conversion channel in {location}.",
                            "recommended_format": "Catalog card + personal broadcast draft",
                        },
                        {
                            "channel": "Email",
                            "priority": "secondary",
                            "rationale": "Ideal for storytelling, product specs, and launch reminders.",
                            "recommended_format": "Editorial launch newsletter",
                        },
                    ],
                }
            )

        if schema is CopyOutput:
            slogans = [
                f"{product_name}: Crafted for Quiet Confidence.",
                f"Elevate Every Ritual with {product_name}.",
                f"Thoughtful {category}, Made to Last.",
                f"{usp} — Now in Your Hands.",
                f"Less Clutter. More {product_name}.",
                f"Designed in Detail. Built for Daily Use.",
                f"The New Standard in {category}.",
                f"Meet {product_name}: Form Meets Function.",
                f"Small-Batch Care for Modern Living.",
                f"Choose Quality That Stays with You.",
            ]
            return schema.model_validate(
                {
                    "slogans": slogans,
                    "favorite_slogans": slogans[:2],
                    "descriptions": {
                        "short": f"{product_name} brings {usp.lower()} to your everyday {category.lower()} routine.",
                        "medium": (
                            f"Designed for discerning buyers in {location}, {product_name} combines "
                            f"{usp.lower()} with dependable everyday performance in a {tone} presentation."
                        ),
                        "long": (
                            f"{product_name} was created for people who notice the details. Every element "
                            f"reflects {usp.lower()}, giving you a {category.lower()} experience that feels "
                            f"intentional from first unboxing to daily use."
                        ),
                        "promotional": (
                            f"Discover {product_name} today—explore the full collection and see how "
                            f"{usp.lower()} upgrades your daily routine."
                        ),
                    },
                    "variations": [
                        {
                            "angle_name": "Benefit-Led",
                            "hook": "Built for daily reliability",
                            "headline": f"Upgrade Your {category} Routine",
                            "body": f"{product_name} delivers {usp.lower()} without unnecessary complexity.",
                            "cta": "Explore Specifications",
                        },
                        {
                            "angle_name": "Emotion-Led",
                            "hook": "The quiet joy of well-made things",
                            "headline": "Objects Worth Keeping",
                            "body": f"Bring warmth and intention to your space with {product_name}.",
                            "cta": "Discover the Story",
                        },
                        {
                            "angle_name": "Offer & Action",
                            "hook": "Ready for your first order?",
                            "headline": f"Experience {product_name} Now",
                            "body": f"Limited studio batch now open for orders across {location}.",
                            "cta": "Shop the Collection",
                        },
                    ],
                    "social_posts": [
                        {
                            "id": "ig-1",
                            "platform": "Instagram",
                            "caption": f"A closer look at {product_name}. {usp}.",
                            "hashtags": ["#AtelierStudio", "#CraftedDaily", "#DesignFirst"],
                            "cta": "Tap link in bio to explore",
                        },
                        {
                            "id": "fb-1",
                            "platform": "Facebook",
                            "caption": f"Looking for thoughtful {category.lower()}? Meet {product_name}—built around {usp.lower()}.",
                            "hashtags": ["#SmallBusiness", "#QualityDesign"],
                            "cta": "Learn More",
                        },
                        {
                            "id": "li-1",
                            "platform": "LinkedIn",
                            "caption": f"Why we focused on {usp.lower()} when bringing {product_name} to market.",
                            "hashtags": ["#ProductCraft", "#BrandBuilding"],
                            "cta": "Read our product brief",
                        },
                        {
                            "id": "x-1",
                            "platform": "X",
                            "caption": f"{product_name}: {usp}. Clean design, zero fluff.",
                            "hashtags": ["#Launch"],
                            "cta": "See details",
                        },
                    ],
                    "email": {
                        "subject_lines": [
                            f"Introducing {product_name}",
                            f"A closer look at {usp.lower()}",
                            f"Inside our new {category.lower()} release",
                        ],
                        "preview_text": f"Discover how {product_name} brings {usp.lower()} to your routine.",
                        "plain_text": (
                            f"Hello,\n\nWe are excited to share {product_name}. "
                            f"Built around {usp.lower()}, it is designed for lasting everyday use.\n\nWarmly,\nThe Team"
                        ),
                        "html_body": (
                            f"<h2>Introducing {product_name}</h2>"
                            f"<p>Built around <strong>{usp}</strong>, designed for lasting everyday use.</p>"
                            f"<p><a href='#'>Explore {product_name}</a></p>"
                        ),
                    },
                    "whatsapp_drafts": [
                        {
                            "id": "wa-1",
                            "label": "Warm Launch Note",
                            "message": f"Hi! We just launched {product_name} — {usp}. Would you like me to share photos and pricing?",
                        },
                        {
                            "id": "wa-2",
                            "label": "Quick Follow-Up",
                            "message": f"Hello! Checking in to see if you had any questions about {product_name}. Happy to help!",
                        },
                    ],
                    "video_scripts": [
                        {
                            "duration_target": 15,
                            "title": "15s Crisp Reveal",
                            "hook": f"Meet {product_name}",
                            "scenes": [
                                {"scene_number": 1, "duration_seconds": 5, "visual": "Close-up pan on product texture", "voiceover": f"Meet {product_name}.", "on_screen_text": product_name},
                                {"scene_number": 2, "duration_seconds": 6, "visual": "Product in real-world use", "voiceover": usp, "on_screen_text": usp},
                                {"scene_number": 3, "duration_seconds": 4, "visual": "Logo & clean end card", "voiceover": "Explore the collection today.", "on_screen_text": "Shop Now"},
                            ],
                        },
                        {
                            "duration_target": 30,
                            "title": "30s Story & Benefit",
                            "hook": "Why settle for ordinary?",
                            "scenes": [
                                {"scene_number": 1, "duration_seconds": 8, "visual": "Everyday clutter vs clean desk", "voiceover": "Everyday objects shape how we feel.", "on_screen_text": "Intentional Design"},
                                {"scene_number": 2, "duration_seconds": 14, "visual": f"Hands interacting with {product_name}", "voiceover": f"{product_name} pairs {usp.lower()} with effortless daily use.", "on_screen_text": usp},
                                {"scene_number": 3, "duration_seconds": 8, "visual": "Full product lineup + URL", "voiceover": f"Order {product_name} online.", "on_screen_text": "Explore Collection"},
                            ],
                        },
                        {
                            "duration_target": 60,
                            "title": "60s Deep Dive",
                            "hook": f"Inside the making of {product_name}",
                            "scenes": [
                                {"scene_number": 1, "duration_seconds": 15, "visual": "Studio workspace & raw materials", "voiceover": f"We started with a simple question for {category.lower()}.", "on_screen_text": "The Craft"},
                                {"scene_number": 2, "duration_seconds": 30, "visual": "Three feature callouts in motion", "voiceover": f"{product_name} delivers {usp.lower()} at every touchpoint.", "on_screen_text": "Built to Last"},
                                {"scene_number": 3, "duration_seconds": 15, "visual": "Customer unboxing & CTA card", "voiceover": "See the full specs and order yours today.", "on_screen_text": "Learn More"},
                            ],
                        },
                    ],
                    "visual_concepts": [
                        {
                            "title": "Warm Editorial Tabletop",
                            "mood": "Calm, tactile, sunlit morning",
                            "composition": "Hero product off-center with soft linen shadow",
                            "color_direction": "Warm parchment, terracotta accent, matte charcoal",
                        },
                        {
                            "title": "Studio Minimalist Plinth",
                            "mood": "Architectural, high-contrast",
                            "composition": "Centered elevation on travertine block",
                            "color_direction": "Cream stone, brushed brass, deep espresso",
                        },
                        {
                            "title": "In-Hand Lifestyle Frame",
                            "mood": "Authentic, human, approachable",
                            "composition": "Natural 45-degree angle in everyday setting",
                            "color_direction": "Soft daylight neutrals with brand accent",
                        },
                    ],
                }
            )

        if schema is ReportSummaryOutput:
            return schema.model_validate(
                {
                    "executive_summary": (
                        f"This campaign positions {product_name} for {location} audiences using a {tone} "
                        f"voice across high-intent visual and direct-messaging channels."
                    ),
                    "kpis": [
                        "Cost per engaged click (CPC) within category benchmark",
                        "Click-through rate (CTR) across primary social creatives",
                        "WhatsApp / Email inquiry conversion rate",
                    ],
                    "risks_and_mitigations": [
                        "Creative fatigue after week 2 → Rotate the 3 distinct copy angles and poster templates.",
                        "Budget concentration risk → Rebalance channel sliders weekly based on early CTR.",
                    ],
                }
            )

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


def _extract_tag(text: str, tag: str) -> str:
    m = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
    return m.group(1).strip() if m else ""


def _build_mock_for_schema(schema: Type[BaseModel], context: str) -> Dict[str, Any]:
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
