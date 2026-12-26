import hashlib
import io
import math
import re
import textwrap
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional, Type, TypeVar

from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel

from app.providers.base import EmbeddingProvider, ImageProvider, TextProvider
from app.schemas.generation import CopyOutput, ReportSummaryOutput, StrategyOutput

T = TypeVar("T", bound=BaseModel)


class MockTextProvider(TextProvider):
    """Deterministic zero-key provider returning rich, schema-valid campaign JSON."""

    provider_name = "mock"
    model_name = "mock-text-v1"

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
                    "promotional_strategies": [
                        f"30-day launch funnel: publish two Instagram Reels per week showing {product_name} in use, retarget 50% viewers with a benefit-led carousel, and send qualified engagers to the product page. Owner: content lead. KPI: 3-second view rate, landing-page CTR, and add-to-cart rate.",
                        f"Creator proof sprint: brief three {category.lower()} creators in {location} to make one honest use-case video and one story Q&A each. Reuse the best cut as paid social creative and respond to comments within 12 hours. KPI: saves, qualified DMs, creator-attributed visits, and cost per inquiry.",
                        f"Warm conversion sequence: segment existing contacts by interest, send a useful product education message on WhatsApp in week 1, a comparison-led email in week 2, and a final product-story reminder in week 3. KPI: reply rate, product-page sessions, and inquiry-to-purchase conversion.",
                    ],
                    "creator_recommendations": [
                        {
                            "creator_type": "Micro creator in the product category (10k–75k followers)",
                            "platform": "Instagram + Reels",
                            "audience_fit": f"Finds {category.lower()} through practical demonstrations and saves; prioritize creators whose comments show purchase intent in {location}.",
                            "discovery_query": f"{location} {category} creator honest review reels",
                            "collaboration_brief": f"Ship {product_name} with a no-script brief: show first impression, one real use case, and the specific reason {usp.lower()} matters. Request raw footage plus a 30-day usage-rights option.",
                            "success_metric": "Saves, qualified comments, creator-link visits, and cost per qualified inquiry",
                        },
                        {
                            "creator_type": "Niche educator or reviewer",
                            "platform": "YouTube Shorts + Instagram",
                            "audience_fit": f"Adds trust for buyers who need evidence and comparisons before choosing {category.lower()}.",
                            "discovery_query": f"best {category} review {location} YouTube Shorts",
                            "collaboration_brief": f"Commission a 45–60 second compare-and-choose video: problem, three product details, who it is for, and a transparent CTA to learn more about {product_name}.",
                            "success_metric": "Average watch time, click-through rate, and assisted conversions",
                        },
                        {
                            "creator_type": "Local lifestyle / community creator",
                            "platform": "Instagram Stories + WhatsApp",
                            "audience_fit": f"Useful for local relevance and direct response among {location} customers with strong peer trust.",
                            "discovery_query": f"{location} lifestyle creator {category} recommendations",
                            "collaboration_brief": f"Create a story sequence with a poll, a real-world demonstration of {product_name}, and a question sticker. Follow with a tracked WhatsApp or website CTA; disclose the partnership.",
                            "success_metric": "Poll responses, sticker replies, tracked visits, and inquiry conversion",
                        },
                    ],
                }
            )

        if schema is CopyOutput:
            tone_key = tone.lower().strip()
            if tone_key == "humorous":
                slogans = [
                    f"{product_name}: Because Boring {category} Is Cancelled.",
                    f"Warning: {product_name} May Cause Extreme Satisfaction.",
                    f"Your Old {category} Just Filed for Retirement.",
                    f"{usp} — Yes, It's Actually That Good.",
                    f"Less Drama. More {product_name}.",
                    f"Officially Smarter Than Your Average {category}.",
                    f"Meet {product_name}: Zero Fluff, Maximum Flex.",
                    f"Upgrade Without the Overthinking.",
                    f"Plot Twist: {category} Can Be Fun.",
                    f"Treat Yourself — Your Future Self Approves.",
                ]
                short_desc = f"{product_name} brings {usp.lower()} without taking itself too seriously."
                promo_desc = f"Tired of forgettable {category.lower()}? {product_name} delivers {usp.lower()} with zero boring compromises."
                ig_cap = f"Plot twist: {product_name} actually lives up to the hype. {usp} — no cape required."
                wa_msg = f"Hey! Quick heads-up: {product_name} just dropped and it's way too good to gatekeep. Want photos & pricing?"
            elif tone_key == "emotional":
                slogans = [
                    f"{product_name}: Made for the Moments That Matter.",
                    f"Feel the Warmth of {usp} Every Day.",
                    f"Crafted with Heart. Kept for Years.",
                    f"Because Everyday Rituals Deserve Care.",
                    f"Bring Quiet Joy Home with {product_name}.",
                    f"Stories Begin with Thoughtful {category}.",
                    f"Designed for People Who Notice the Little Things.",
                    f"More Than {category} — A Daily Companion.",
                    f"Warmth, Care, and {product_name}.",
                    f"Keep What Moves You.",
                ]
                short_desc = f"{product_name} brings heartfelt {usp.lower()} into the moments you cherish."
                promo_desc = f"Every detail of {product_name} is shaped around {usp.lower()}, turning ordinary routines into meaningful rituals."
                ig_cap = f"Some things are made to be kept, not replaced. Experience {product_name} — {usp}."
                wa_msg = f"Warm hello! We'd love to share the story behind {product_name} and how it brings {usp.lower()} to your home."
            elif tone_key == "persuasive":
                slogans = [
                    f"Get {product_name} Today — Experience {usp}.",
                    f"Why Settle for Less? Switch to {product_name}.",
                    f"Proven {usp} — Limited Studio Batch.",
                    f"Upgrade Your {category} in One Smart Move.",
                    f"Don't Miss Out on {product_name}.",
                    f"Built to Outperform. Priced to Move.",
                    f"Claim Yours Before This Batch Sells Out.",
                    f"Real Results. Zero Compromises.",
                    f"The Smarter Choice in {category}.",
                    f"Act Now — Feel the Difference Today.",
                ]
                short_desc = f"Upgrade immediately with {product_name}: proven {usp.lower()} ready to ship."
                promo_desc = f"Stop settling for average {category.lower()}. Choose {product_name} for {usp.lower()} and order from this batch today."
                ig_cap = f"Ready for an instant upgrade? {product_name} delivers {usp}. Tap to claim yours before stock runs out."
                wa_msg = f"Hi! {product_name} is now available with {usp.lower()}. Reply YES to reserve yours before this batch closes."
            else:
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
                short_desc = f"{product_name} brings {usp.lower()} to your everyday {category.lower()} routine."
                promo_desc = f"Discover {product_name} today—explore the full collection and see how {usp.lower()} upgrades your daily routine."
                ig_cap = f"A closer look at {product_name}. {usp}."
                wa_msg = f"Hi! We just launched {product_name} — {usp}. Would you like me to share photos and pricing?"

            return schema.model_validate(
                {
                    "slogans": slogans,
                    "favorite_slogans": slogans[:2],
                    "descriptions": {
                        "short": short_desc,
                        "medium": (
                            f"Designed for discerning buyers in {location}, {product_name} combines "
                            f"{usp.lower()} with dependable everyday performance in a {tone} presentation."
                        ),
                        "long": (
                            f"{product_name} was created for people who notice the details. Every element "
                            f"reflects {usp.lower()}, giving you a {category.lower()} experience that feels "
                            f"intentional from first unboxing to daily use."
                        ),
                        "promotional": promo_desc,
                    },
                    "variations": [
                        {
                            "angle_name": f"Benefit-Led ({tone.title()})",
                            "hook": slogans[0],
                            "headline": f"Upgrade Your {category} Routine",
                            "body": short_desc,
                            "cta": "Explore Specifications",
                        },
                        {
                            "angle_name": f"Story-Led ({tone.title()})",
                            "hook": slogans[1],
                            "headline": "Objects Worth Keeping",
                            "body": promo_desc,
                            "cta": "Discover the Story",
                        },
                        {
                            "angle_name": f"Action-Led ({tone.title()})",
                            "hook": slogans[2],
                            "headline": f"Experience {product_name} Now",
                            "body": f"Limited studio batch now open for orders across {location}.",
                            "cta": "Shop the Collection",
                        },
                    ],
                    "social_posts": [
                        {
                            "id": "ig-1",
                            "platform": "Instagram",
                            "caption": ig_cap,
                            "hashtags": ["#AtelierStudio", "#CraftedDaily", "#DesignFirst"],
                            "cta": "Tap link in bio to explore",
                        },
                        {
                            "id": "fb-1",
                            "platform": "Facebook",
                            "caption": f"[{tone.title()}] {promo_desc}",
                            "hashtags": ["#SmallBusiness", "#QualityDesign"],
                            "cta": "Learn More",
                        },
                        {
                            "id": "li-1",
                            "platform": "LinkedIn",
                            "caption": f"Why we focused on {usp.lower()} when bringing {product_name} to market ({tone} edition).",
                            "hashtags": ["#ProductCraft", "#BrandBuilding"],
                            "cta": "Read our product brief",
                        },
                        {
                            "id": "x-1",
                            "platform": "X",
                            "caption": f"{slogans[0]} {usp}.",
                            "hashtags": ["#Launch"],
                            "cta": "See details",
                        },
                    ],
                    "email": {
                        "subject_lines": [
                            slogans[0],
                            slogans[1],
                            f"Inside our new {category.lower()} release",
                        ],
                        "preview_text": short_desc,
                        "plain_text": (
                            f"Hello,\n\n{promo_desc}\n\nWarmly,\nThe Team"
                        ),
                        "html_body": (
                            f"<h2>{slogans[0]}</h2>"
                            f"<p>{promo_desc}</p>"
                            f"<p><a href='#'>Explore {product_name}</a></p>"
                        ),
                    },
                    "whatsapp_drafts": [
                        {
                            "id": "wa-1",
                            "label": f"{tone.title()} Launch Note",
                            "message": wa_msg,
                        },
                        {
                            "id": "wa-2",
                            "label": "Quick Follow-Up",
                            "message": f"Hello! Checking in to see if you had any questions about {product_name} ({slogans[0]}). Happy to help!",
                        },
                    ],
                    "video_scripts": [
                        {
                            "duration_target": 15,
                            "title": "15s Crisp Reveal",
                            "hook": f"Meet {product_name}",
                            "scenes": [
                                {"scene_number": 1, "duration_seconds": 5, "visual": "Close-up macro push-in on product texture, daylight, 4:5 safe crop", "voiceover": f"Meet {product_name}.", "on_screen_text": product_name},
                                {"scene_number": 2, "duration_seconds": 6, "visual": "Hands demonstrate the product in a real home setting; cut on action", "voiceover": usp, "on_screen_text": usp},
                                {"scene_number": 3, "duration_seconds": 4, "visual": "Hero product, logo and URL on a clean end card with a slow pull-back", "voiceover": "Explore the collection today.", "on_screen_text": "Shop Now"},
                            ],
                            "generation_prompt": f"Create a premium 15-second vertical 9:16 marketing Reel for {product_name}. Use the supplied product image as the exact visual reference; preserve shape, color, logo and packaging. Scene 1: 5s macro push-in with soft daylight and shallow depth of field. Scene 2: 6s hands demonstrate the product in a believable home setting. Scene 3: 4s hero end card with logo, website-safe lower third and CTA. Editorial commercial lighting, smooth match cuts, no extra objects, no invented text, keep the center and lower third text-safe.",
                            "audio_direction": "Warm, modern instrumental beat at 95 BPM; subtle tactile foley; confident voiceover, no distracting lyrics.",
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
                            "generation_prompt": f"Create a 30-second 9:16 product-story advertisement for {product_name}. Start with an 8-second relatable before/after problem in a real {location} home, then 14 seconds of close, stable hands-on demonstration highlighting {usp}, ending with an 8-second product lineup and CTA. Use the supplied product image as source of truth, natural skin tones, controlled brand palette, clear text-safe margins, no unsupported claims, polished social-ad pacing.",
                            "audio_direction": "Conversational voiceover with a light rhythmic bed; add a small transition swell at the product reveal and a clean CTA button sound.",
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
                            "generation_prompt": f"Create a 60-second 16:9 + 9:16 adaptable brand film for {product_name}. Show the studio or product context, three intentional detail shots explaining {usp}, a real use case, and a final logo/URL end card. Keep product continuity exact to the supplied image, use soft directional light, deliberate camera movement, readable lower-third text-safe space, and a persuasive but honest CTA to explore the product.",
                            "audio_direction": "Documentary-style warm narration, restrained ambient music, tactile foley under detail shots, and a clear final CTA pause.",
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

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> str:
        product_name = _extract_tag(user_prompt, "product_name") or "your product"
        return (
            f"[Mock Response] Based on your campaign context for {product_name}: "
            "Focus on a clear value proposition, authentic visuals, and a direct call to action."
        )

    async def stream_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.6,
    ) -> AsyncIterator[str]:
        text = await self.generate_text(system_prompt, user_prompt, temperature=temperature)
        for word in text.split(" "):
            yield word + " "


class MockImageProvider(ImageProvider):
    """Returns None for background auto-compositing, and provides clearly labeled mock preview PNGs."""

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
        return None

    async def generate_mock_preview(
        self,
        prompt: str,
        width: int,
        height: int,
        *,
        style: Optional[str] = None,
        reference_images: Optional[List[bytes]] = None,
    ) -> bytes:
        """Render a stylized, clearly watermarked mock preview PNG for zero-key local mode."""
        palettes = {
            "editorial_studio": ((246, 241, 231), (123, 45, 38), (28, 26, 23)),
            "minimalist_plinth": ((239, 236, 230), (176, 141, 87), (26, 24, 21)),
            "warm_lifestyle": ((245, 234, 219), (168, 92, 58), (44, 30, 22)),
            "dramatic_luxury": ((18, 16, 14), (212, 175, 106), (243, 237, 224)),
            "botanical_natural": ((228, 236, 224), (79, 109, 82), (27, 38, 28)),
            "bold_commercial": ((26, 24, 21), (224, 159, 62), (255, 255, 255)),
        }
        base_color, accent_color, text_color = palettes.get(
            (style or "").lower(), palettes["editorial_studio"]
        )

        # Render smoothly at max 1080px on the longest side for fast local response
        scale = min(1.0, 1080.0 / max(width, height, 1))
        w = max(320, int(width * scale))
        h = max(320, int(height * scale))

        img = Image.new("RGBA", (w, h), base_color + (255,))
        draw = ImageDraw.Draw(img)

        # Soft architectural gradient & studio shapes
        for y in range(0, h, 4):
            t = y / max(h - 1, 1)
            r = int(base_color[0] * (1 - 0.14 * t) + accent_color[0] * (0.14 * t))
            g = int(base_color[1] * (1 - 0.14 * t) + accent_color[1] * (0.14 * t))
            b = int(base_color[2] * (1 - 0.14 * t) + accent_color[2] * (0.14 * t))
            draw.rectangle([0, y, w, y + 4], fill=(r, g, b, 255))

        draw.ellipse([int(w * 0.52), int(-h * 0.18), int(w * 1.18), int(h * 0.54)], fill=accent_color + (48,))
        draw.ellipse([int(-w * 0.22), int(h * 0.45), int(w * 0.48), int(h * 1.08)], fill=accent_color + (36,))
        # Subtle plinth shelf
        draw.rounded_rectangle(
            [int(w * 0.18), int(h * 0.58), int(w * 0.82), int(h * 0.64)],
            radius=16,
            fill=accent_color + (65,),
        )

        # Optionally blend the first reference image subtly on the studio plinth
        if reference_images:
            try:
                with Image.open(io.BytesIO(reference_images[0])) as ref:
                    ref_rgba = ref.convert("RGBA")
                    ref_rgba.thumbnail((int(w * 0.48), int(h * 0.40)), Image.Resampling.LANCZOS)
                    rx = (w - ref_rgba.width) // 2
                    ry = int(h * 0.58) - ref_rgba.height
                    img.alpha_composite(ref_rgba, (max(0, rx), max(0, ry)))
            except Exception:
                pass

        # Load font with safe fallback
        def _font(sz: int) -> ImageFont.ImageFont:
            for path in (
                "C:/Windows/Fonts/arialbd.ttf",
                "C:/Windows/Fonts/georgia.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            ):
                if Path(path).exists():
                    try:
                        return ImageFont.truetype(path, sz)
                    except Exception:
                        pass
            return ImageFont.load_default()

        # Clear MOCK PREVIEW watermark pill
        badge_font = _font(max(14, int(min(w, h) * 0.024)))
        badge_text = "MOCK PREVIEW  •  NOT AI GENERATED"
        bw = int(min(w * 0.82, max(280, len(badge_text) * min(w, h) * 0.0155)))
        bh = max(32, int(min(w, h) * 0.056))
        bx1 = (w - bw) // 2
        by1 = int(h * 0.06)
        draw.rounded_rectangle([bx1, by1, bx1 + bw, by1 + bh], radius=bh // 2, fill=accent_color + (235,))
        bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((bx1 + (bw - tw) // 2, by1 + (bh - th) // 2 - 2), badge_text, fill=(255, 252, 245, 255), font=badge_font)

        # Short prompt snippet at mid-bottom
        note_font = _font(max(12, int(min(w, h) * 0.019)))
        snippet = textwrap.shorten(prompt.replace("\n", " ").strip(), width=92, placeholder="…")
        wrapped = textwrap.fill(snippet, width=38)
        draw.multiline_text(
            (int(w * 0.08), int(h * 0.67)),
            f"Style: {(style or 'editorial_studio').replace('_', ' ').title()}\n{wrapped}",
            fill=text_color + (165,),
            font=note_font,
            spacing=6,
        )

        out = io.BytesIO()
        img.convert("RGB").save(out, format="PNG", optimize=True)
        return out.getvalue()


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
