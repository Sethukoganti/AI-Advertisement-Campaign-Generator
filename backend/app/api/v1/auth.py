from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.api.deps import get_current_user, rate_limit
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import create_access_token, hash_password, verify_password
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    UserPreferences,
    UserPublic,
    UserUpdateRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"], dependencies=[Depends(rate_limit)])


def _to_public_user(doc: dict) -> UserPublic:
    return UserPublic(
        id=str(doc["_id"]),
        email=doc["email"],
        full_name=doc["full_name"],
        preferences=UserPreferences(**doc.get("preferences", {})),
        created_at=doc["created_at"],
    )


@router.post("/register", response_model=AuthResponse, status_code=201)
async def register(payload: RegisterRequest, db: AsyncDatabase = Depends(get_db)) -> AuthResponse:
    settings = get_settings()
    email = payload.email.lower().strip()
    existing = await db["users"].find_one({"email": email})
    if existing:
        raise AppError("EMAIL_EXISTS", "An account with this email already exists", status_code=409)

    now = datetime.now(timezone.utc)
    doc = {
        "email": email,
        "password_hash": hash_password(payload.password),
        "full_name": payload.full_name.strip(),
        "preferences": {
            "theme": "system",
            "default_currency": settings.default_currency,
        },
        "created_at": now,
        "updated_at": now,
    }
    try:
        res = await db["users"].insert_one(doc)
    except DuplicateKeyError as exc:
        raise AppError("EMAIL_EXISTS", "An account with this email already exists", status_code=409) from exc

    doc["_id"] = res.inserted_id
    await _seed_demo_campaign(db, res.inserted_id)
    token = create_access_token(str(res.inserted_id))
    return AuthResponse(access_token=token, user=_to_public_user(doc))


async def _seed_demo_campaign(db: AsyncDatabase, user_id) -> None:
    from app.services.budget_engine import compute_budget_plan
    from app.services.calendar_service import generate_calendar_events

    now = datetime.now(timezone.utc)
    brief = {
        "product": {
            "name": "Kora Ceramic Pour-Over",
            "category": "Homeware",
            "description": "Hand-glazed stoneware coffee dripper crafted in small batches in Jaipur.",
            "features": ["Heat-retaining stoneware", "Spiral interior ribs", "Dishwasher safe"],
            "price": "₹2,400",
            "usp": "Small-batch artisanal glaze for café-grade extraction",
            "website": "https://example.com/kora",
        },
        "audience": {
            "age_groups": ["25–34", "35–44"],
            "interests": ["Specialty coffee", "Minimalist homeware"],
            "customer_categories": ["Urban professionals", "Home baristas"],
            "location": "India",
        },
        "objective_budget": {
            "objective": "Product Launch & Direct Orders",
            "platforms": ["Instagram", "Facebook", "WhatsApp", "Email"],
            "duration_days": 30,
            "budget": 30000.0,
            "currency": "INR",
        },
        "tone_language": {"tone": "professional", "language": "English"},
        "asset_ids": [],
    }
    outputs = {
        "positioning": "Position Kora Ceramic Pour-Over as a tactile, small-batch Jaipur coffee ritual.",
        "slogans": [
            "Brew Slow. Taste the Craft.",
            "Small-Batch Stoneware for Morning Rituals.",
            "Jaipur Clay Meets Pour-Over Precision.",
            "Quiet Design for Everyday Coffee.",
            "Heat-Retaining Glaze, Café-Grade Cup.",
            "Crafted by Hand, Brewed by You.",
            "Warmth in Every Pour.",
            "Beyond Plastic Drippers.",
            "Tactile Ceramics for Home Baristas.",
            "One Dripper. Endless Mornings.",
        ],
        "favorite_slogans": ["Brew Slow. Taste the Craft."],
        "descriptions": {
            "short": "Hand-glazed Jaipur stoneware pour-over dripper for balanced extraction.",
            "medium": "Crafted in small batches, Kora retains brewing heat naturally and elevates your daily pour-over ritual.",
            "long": "Kora Ceramic Pour-Over pairs spiral interior ribs with heat-retaining stoneware so every morning cup brews evenly without bitterness.",
            "promotional": "Discover the limited Jaipur studio batch of Kora Ceramic Pour-Over today.",
        },
        "variations": [
            {"angle_name": "Craft & Origin", "hook": "Made in Jaipur", "headline": "Wheel-Thrown Precision", "body": "Small-batch stoneware that holds heat longer.", "cta": "Explore the Batch"},
            {"angle_name": "Morning Ritual", "hook": "Slow down your 8 AM", "headline": "A Calmer Cup", "body": "Spiral ribs guide water evenly for clean flavor.", "cta": "Shop Kora"},
            {"angle_name": "Direct Value", "hook": "Upgrade from plastic", "headline": "Built for Years", "body": "Dishwasher-safe glazed ceramic at ₹2,400.", "cta": "Order Now"},
        ],
        "social_posts": [
            {"id": "ig-1", "platform": "Instagram", "caption": "Morning light on fresh Jaipur glaze. Meet Kora.", "hashtags": ["#PourOver", "#JaipurCraft", "#CoffeeRitual"], "cta": "Link in bio"},
            {"id": "fb-1", "platform": "Facebook", "caption": "Upgrade your home coffee bar with hand-glazed stoneware.", "hashtags": ["#HomeBarista", "#SmallBatch"], "cta": "Shop Now"},
            {"id": "li-1", "platform": "LinkedIn", "caption": "How we partnered with Jaipur ceramicists to build Kora.", "hashtags": ["#DesignCraft", "#D2C"], "cta": "Read story"},
            {"id": "x-1", "platform": "X", "caption": "Stoneware holds heat better than plastic. Meet Kora Pour-Over.", "hashtags": ["#SpecialtyCoffee"], "cta": "See specs"},
        ],
        "email": {
            "subject_lines": ["Meet Kora: Small-batch stoneware", "A calmer morning pour-over", "Inside our Jaipur ceramic batch"],
            "preview_text": "Hand-glazed stoneware for café-grade extraction at home.",
            "plain_text": "Hello,\n\nMeet Kora Ceramic Pour-Over—crafted in Jaipur for even, heat-stable brewing.\n\nWarmly,\nAtelier",
            "html_body": "<h2>Meet Kora Ceramic Pour-Over</h2><p>Crafted in Jaipur for heat-stable brewing.</p>",
        },
        "whatsapp_drafts": [
            {"id": "wa-1", "label": "Launch Broadcast", "message": "Hi! Our new Kora Ceramic Pour-Over (₹2,400) batch from Jaipur is live. Want to see studio photos?"},
            {"id": "wa-2", "label": "Order Check-in", "message": "Hello! Let us know if you'd like filter paper recommendations for your Kora dripper."},
        ],
        "video_scripts": [
            {
                "duration_target": 15,
                "title": "15s Pour Reveal",
                "hook": "Watch the bloom",
                "scenes": [
                    {"scene_number": 1, "duration_seconds": 5, "visual": "Hot water hitting coffee grounds", "voiceover": "Great coffee starts with steady heat.", "on_screen_text": "Kora Stoneware"},
                    {"scene_number": 2, "duration_seconds": 6, "visual": "Close-up of glazed spiral ribs", "voiceover": "Hand-glazed in Jaipur.", "on_screen_text": "Even Extraction"},
                    {"scene_number": 3, "duration_seconds": 4, "visual": "Cup served on linen table", "voiceover": "Order yours today.", "on_screen_text": "₹2,400"},
                ],
            },
            {
                "duration_target": 30,
                "title": "30s Studio Story",
                "hook": "Why stoneware?",
                "scenes": [
                    {"scene_number": 1, "duration_seconds": 10, "visual": "Potter shaping clay on wheel", "voiceover": "Every Kora dripper begins in a Jaipur studio.", "on_screen_text": "Small-Batch Craft"},
                    {"scene_number": 2, "duration_seconds": 12, "visual": "Pour-over extraction close-up", "voiceover": "Thick ceramic walls lock in brewing temperature.", "on_screen_text": "Heat Retention"},
                    {"scene_number": 3, "duration_seconds": 8, "visual": "Logo & URL", "voiceover": "Bring calm craft to your morning.", "on_screen_text": "Shop Kora"},
                ],
            },
            {
                "duration_target": 60,
                "title": "60s Barista Guide",
                "hook": "3 steps to a cleaner cup",
                "scenes": [
                    {"scene_number": 1, "duration_seconds": 20, "visual": "Rinsing paper filter in Kora", "voiceover": "Preheat your stoneware dripper first.", "on_screen_text": "Step 1: Rinse"},
                    {"scene_number": 2, "duration_seconds": 25, "visual": "Slow spiral pour", "voiceover": "Pour in slow circles for 45 seconds.", "on_screen_text": "Step 2: Bloom"},
                    {"scene_number": 3, "duration_seconds": 15, "visual": "Finished carafe", "voiceover": "Taste the clarity of Kora.", "on_screen_text": "Order Now"},
                ],
            },
        ],
        "visual_concepts": [
            {"title": "Sunlit Jaipur Linen", "mood": "Warm editorial", "composition": "45-degree tabletop", "color_direction": "Ivory & Terracotta"},
            {"title": "Travertine Plinth", "mood": "Architectural", "composition": "Centered hero", "color_direction": "Cream & Gold"},
            {"title": "Barista Hands", "mood": "Tactile", "composition": "Over-the-shoulder pour", "color_direction": "Espresso & Warm Wood"},
        ],
        "personas": [
            {"name": "Aarav — Home Barista", "age_range": "25–34", "occupation": "Architect", "pain_points": ["Plastic drippers cool fast"], "motivations": ["Clean flavor", "Design"], "preferred_channels": ["Instagram", "Email"]},
            {"name": "Meera — Gift Curator", "age_range": "35–44", "occupation": "Studio Lead", "pain_points": ["Generic gifts"], "motivations": ["Artisanal origin"], "preferred_channels": ["WhatsApp", "Facebook"]},
        ],
        "persona_strategies": {
            "Aarav — Home Barista": "Highlight thermal stability and spiral rib geometry.",
            "Meera — Gift Curator": "Showcase Jaipur craftsmanship and gift-ready packaging.",
        },
        "channels": [
            {"channel": "Instagram", "priority": "primary", "rationale": "Visual coffee rituals convert well on Reels.", "recommended_format": "4:5 Carousel"},
            {"channel": "WhatsApp", "priority": "primary", "rationale": "High direct conversion in India.", "recommended_format": "Broadcast + catalog"},
        ],
        "posters": [
            {"id": "poster-1", "template_id": "editorial_ivory", "aspect_ratio": "1:1", "headline": "Brew Slow. Taste the Craft.", "subheadline": "Jaipur Stoneware Pour-Over", "cta_text": "Shop Now"}
        ],
        "calendar_events": generate_calendar_events("Kora Ceramic Pour-Over", ["Instagram", "Facebook", "WhatsApp", "Email"], 30),
        "budget_plan": compute_budget_plan(30000.0, "INR", ["Instagram", "Facebook", "WhatsApp", "Email"], 30),
        "report_summary": {
            "executive_summary": "A 30-day launch campaign for Kora Ceramic Pour-Over targeting urban Indian home baristas and gift buyers.",
            "kpis": ["Instagram Reel CTR > 1.8%", "WhatsApp inquiry conversion > 12%", "Blended CPC under ₹14"],
            "risks_and_mitigations": ["Ad fatigue → Rotate 3 copy angles weekly."],
        },
        "flagged_claims": [],
    }
    await db["campaigns"].insert_one(
        {
            "user_id": user_id,
            "title": "Kora Ceramic Pour-Over (Demo)",
            "status": "ready",
            "is_demo": True,
            "brief": brief,
            "outputs": outputs,
            "created_at": now,
            "updated_at": now,
        }
    )


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: AsyncDatabase = Depends(get_db)) -> AuthResponse:
    email = payload.email.lower().strip()
    user = await db["users"].find_one({"email": email})
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise AppError("INVALID_CREDENTIALS", "Invalid email or password", status_code=401)
    token = create_access_token(str(user["_id"]))
    return AuthResponse(access_token=token, user=_to_public_user(user))


@router.get("/me", response_model=UserPublic)
async def me(current_user: dict = Depends(get_current_user)) -> UserPublic:
    return _to_public_user(current_user)


@router.patch("/me", response_model=UserPublic)
async def update_me(
    payload: UserUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
) -> UserPublic:
    updates: dict = {"updated_at": datetime.now(timezone.utc)}
    if payload.full_name is not None:
        updates["full_name"] = payload.full_name.strip()
    if payload.preferences is not None:
        updates["preferences"] = payload.preferences.model_dump()

    await db["users"].update_one({"_id": current_user["_id"]}, {"$set": updates})
    updated = await db["users"].find_one({"_id": current_user["_id"]})
    return _to_public_user(updated)
