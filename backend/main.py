#!/usr/bin/env python
"""Backend: AI Advertisement Campaign Generator API"""
import os
import secrets
from fastapi import Request, Response, HTTPException
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
import uuid
import os
import base64
import json
import asyncio
from datetime import datetime
from enum import Enum
import numpy as np
from pymongo import MongoClient
import faiss
from dotenv import load_dotenv

load_dotenv()

# FastAPI app
app = FastAPI(
    title="AI Advertisement Campaign Generator API",
    description="Full-stack AI-powered ad campaign generator",
    version="2.0.0"
)
@app.get("/api/metrics")
def metrics(request: Request):
    token = os.getenv("METRICS_TOKEN")

    authorization = request.headers.get("Authorization", "")

    if not token:
        raise HTTPException(
            status_code=503,
            detail="Metrics token not configured"
        )

    if not secrets.compare_digest(
        authorization.encode(),
        f"Bearer {token}".encode()
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized"
        )

    return Response(
        content=generate_latest(),
        headers={"Content-Type": CONTENT_TYPE_LATEST}
    )
# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB
mongo_client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017"))
db = mongo_client.ad_campaigns
campaigns_collection = db.campaigns
products_collection = db.products
audiences_collection = db.audiences

# FAISS index
faiss_index = faiss.IndexFlatL2(384)

class Tone(str, Enum):
    PROFESSIONAL = "professional"
    EMOTIONAL = "emotional"
    HUMOROUS = "humorous"
    PERSUASIVE = "persuasive"

class Objective(str, Enum):
    AWARENESS = "awareness"
    LEADS = "leads"
    SALES = "sales"
    ENGAGEMENT = "engagement"

class CustomerCategory(str, Enum):
    B2C = "B2C"
    B2B = "B2B"
    BOTH = "both"

# Pydantic models
class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=10, max_length=2000)
    category: str = Field(..., min_length=1, max_length=100)
    usp: List[str] = Field(default_factory=list)
    price_range: Optional[str] = Field(None, max_length=100)
    brand_colors: Optional[List[str]] = Field(default_factory=list, max_length=10)

class ProductCreate(ProductBase):
    pass

class ProductResponse(ProductBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True

class AudienceBase(BaseModel):
    age_range: str = Field(..., min_length=3, max_length=20)
    interests: List[str] = Field(default_factory=list)
    pain_points: List[str] = Field(default_factory=list)
    customer_category: CustomerCategory = Field(default_factory=CustomerCategory.B2C)
    demographics: Optional[Dict[str, Any]] = Field(default_factory=dict)

class AudienceCreate(AudienceBase):
    pass

class AudienceResponse(AudienceBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True

class CampaignBase(BaseModel):
    product_id: str
    audience_id: str
    objective: Objective
    budget: float = Field(ge=0, le=1000000)
    tone: Tone = Tone.PROFESSIONAL
    status: str = Field(default="draft", max_length=50)

class CampaignCreate(CampaignBase):
    pass

class CampaignResponse(CampaignBase):
    id: str
    campaign_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class Slogan(BaseModel):
    text: str
    rationale: str
    emotion_tag: Tone
    character_count: int
    variation_number: int

class SocialCaption(BaseModel):
    platform: str
    caption: str
    hashtags: List[str]
    cta: str

class EmailDraft(BaseModel):
    tone: Tone
    subject: str
    body_html: str
    subject_ab_variants: List[str] = Field(default_factory=list)

class WhatsAppMessage(BaseModel):
    tone: Tone
    short_format: str
    long_format: str

class VideoScene(BaseModel):
    scene_number: str
    time_range: str
    visual_description: str
    on_screen_text: str
    voiceover: str
    sound_effect: str

class VideoScript(BaseModel):
    duration: int
    scenes: List[VideoScene]
    cta_scene: VideoScene
    summary: str

class ChannelRecommendation(BaseModel):
    channel: str
    allocation_percentage: float
    estimated_reach: int
    estimated_clicks: int
    estimated_conversions: int
    cost_per_impression: float
    reasoning: str

class GenerationRequest(BaseModel):
    product_id: str
    audience_id: Optional[str] = None
    objective: Optional[Objective] = Objective.AWARENESS
    budget: Optional[float] = 5000.0
    tone: Optional[Tone] = Tone.PROFESSIONAL
    platform: Optional[str] = "instagram"
    duration: Optional[int] = 30
    count: Optional[int] = 10

class CampaignReport(BaseModel):
    report_id: str
    generated_at: datetime
    product_summary: str
    audience_summary: str
    creative_output: Dict[str, Any]
    channel_strategy: List[ChannelRecommendation]
    budget_allocation: Dict[str, float]
    content_calendar: List[Dict[str, Any]]
    implementation_checklist: List[str]

# In-memory storage for generated content (replace with Redis in production)
generated_content: Dict[str, Dict] = {}

# Helper functions
def generate_slogans(product: dict, audience: dict, objective: Objective, tone: Tone, count: int = 10) -> List[Slogan]:
    """Generate slogan variations using prompt chaining"""
    tone_tags = {
        Tone.PROFESSIONAL: "professional, corporate, trustworthy",
        Tone.EMOTIONAL: "emotional, storytelling, heartfelt",
        Tone.HUMOROUS: "humorous, witty, relatable",
        Tone.PERSUASIVE: "persuasive, urgency, benefit-driven"
    }

    tags = tone_tags.get(tone, "professional")
    slogans = []

    for i in range(count):
        # Generate varied slogans based on index
        if i < 3:
            text = f"Quality Choice {i+1}: Elevate your {objective.value} with {product['name']}"
        elif i < 6:
            text = f"Creative Approach {i-2}: Transform your {objective.value} journey"
        else:
            text = f"Innovative Solution {i-5}: Master {objective.value} today"

        rationale = f"Appeals to {audience.get('age_range', 'target')} interested in {audience.get('interests', ['growth'])[:1]} with {tags} tone"
        char_count = len(text)

        slogans.append(Slogan(
            text=text,
            rationale=rationale,
            emotion_tag=tone,
            character_count=char_count,
            variation_number=i + 1
        ))

    return slogans

def generate_product_description(product: dict, tone: Tone) -> str:
    """Generate product descriptions using AIDA framework"""
    tone_guidelines = {
        Tone.PROFESSIONAL: "concise, data-driven, feature-focused",
        Tone.EMOTIONAL: "story-driven, evocative, experience-focused",
        Tone.HUMOROUS: "light-hearted, playful, joke-friendly",
        Tone.PERSUASIVE: "benefit-heavy, FOMO, action-oriented"
    }

    tone_desc = tone_guidelines.get(tone, "professional")
    name = product.get('name', 'our product')
    desc = product.get('description', 'innovative solution')

    return f"""🚀 **Introducing {name}**

{desc}

Why choose {name.lower()}? We've designed this {tone_desc} experience with your success in mind. Whether you're looking to solve {name.lower()} challenges or simply explore new possibilities, our solution adapts to your needs.

**Key Benefits:**
- Seamless integration into existing workflows
- Measurable results from day one
- Dedicated support when you need it

Join thousands of satisfied customers who have transformed their {name.lower()} journey. Ready to elevate your experience?"""

def generate_social_captions(product: dict, audience: dict, objective: Objective, tone: Tone, platform: str) -> SocialCaption:
    """Generate platform-specific social media captions"""
    base_text = f"{product.get('name', 'Our product')} is here to transform your {objective.value} journey!"

    platform_configs = {
        "instagram": {
            "hashtags": ["#innovation", "#marketing", "#business", "#growth", f"#{product.get('name', 'Product').replace(' ', '')}"],
            "cta": "Read more: [Link in bio]"
        },
        "facebook": {
            "hashtags": ["#business", "#entrepreneurship", "#innovation", "#success"],
            "cta": "Share your thoughts below!"
        },
        "linkedin": {
            "hashtags": ["#innovation", "#businessstrategy", "#leadership", "#marketing"],
            "cta": "Connect to discuss further"
        },
        "twitter": {
            "hashtags": ["#Marketing", "#Business", "#Growth", "#Entrepreneur"],
            "cta": "Click to learn more"
        },
        "tiktok": {
            "hashtags": ["#FYP", "#Marketing", "#Business", "#Trending"],
            "cta": "Watch full video"
        }
    }

    config = platform_configs.get(platform, platform_configs["instagram"])
    hashtags = config["hashtags"][:6]  # Limit to 6

    caption = f"""🎯 {base_text}

💡 Quick tip: Did you know?

{product.get('name', 'Product')} #Marketing #Business #Growth {hashtags[0] if hashtags else ''}"""

    return SocialCaption(
        platform=platform,
        caption=caption,
        hashtags=hashtags,
        cta=config["cta"]
    )

def generate_email_drafts(product: dict, audience: dict, objective: Objective, tone: Tone) -> EmailDraft:
    """Generate email campaign drafts"""
    tone_names = {
        Tone.PROFESSIONAL: "Professional",
        Tone.EMOTIONAL: "Emotional",
        Tone.HUMOROUS: "Humorous",
        Tone.PERSUASIVE: "Persuasive"
    }

    tone_name = tone_names.get(tone, "Professional")

    subject_map = {
        Tone.PROFESSIONAL: f"Transform Your {objective.value.title()} Strategy with {product.get('name', 'Our Solution')}",
        Tone.EMOTIONAL: f"You've Gotta See This {product.get('name', 'Innovation')}",
        Tone.HUMOROUS: f"Hey {audience.get('age_range', 'Friend')}, Check This Out 👀",
        Tone.PERSUASIVE: f"Last Chance: Optimize Your {objective.value.title()} Results"
    }

    body_map = {
        Tone.PROFESSIONAL: f"""<html>
    <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <h2 style="color: #2c3e50;">{subject_map[Tone.PROFESSIONAL]}</h2>
        <p>Dear {audience.get('age_range', 'Valued Customer')},</p>
        <p>Are you ready to revolutionize your {objective.value} approach?</p>
        <p>{product.get('description', 'Our innovative solution helps you achieve your goals faster and more efficiently.')} </p>
        <div style="background: #ecf0f1; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <h3>🎯 Key Benefits</h3>
            <ul>
                <li>Accelerate your {objective.value} results</li>
                <li>Save time and resources</li>
                <li>Measurable ROI from day one</li>
            </ul>
        </div>
        <a href="#" style="background: #3498db; color: white; padding: 12px 24px; text-decoration: none; border-radius: 25px; font-weight: bold;">Get Started Today</a>
        <p>Best regards,<br/>The {product.get('name', 'Team')} Team</p>
        <hr style="margin: 30px 0;">
        <small style="color: #7f8c8d;">© {datetime.now().year} {product.get('name', 'Company')}. All rights reserved.</small>
    </body>
    </html>""",

        Tone.EMOTIONAL: f"""<html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; max-width: 600px; margin: 0 auto;">
        <h3>{subject_map[Tone.EMOTIONAL]}</h3>
        <p>Hi {audience.get('name', 'there')},</p>
        <p>We just discovered something amazing that could change the way you approach {objective.value}. </p>
        <p>{product.get('description', 'A breakthrough solution designed with you in mind.')}</p>
        <p>Don't miss out on this opportunity to transform your results.</p>
        <p>Reply to this email and let's chat about how we can help you succeed!</p>
        <p>Warmly,<br/>{product.get('name', 'Team')}</p>
    </body>
    </html>""",

        Tone.HUMOROUS: f"""<html>
    <body style="font-family: Arial, sans-serif; line-height: 1.6; max-width: 600px; margin: 0 auto; color: #333;">
        <h3>{subject_map[Tone.HUMOROUS]}</h3>
        <p>Hey {audience.get('name', 'friend')}! 👋</p>
        <p>Guess what? We found something {product.get('name', 'super cool')} that's perfect for anyone dealing with {audience.get('pain_points', ['challenges'])[0] if audience.get('pain_points') else 'challenges'}.</p>
        <p>No really, you need to see this. It's basically a game-changer for {objective.value}.</p>
        <p>Just kidding... or am I? 😄</p>
        <p>Seriously though, {product.get('description', 'This looks amazing.')}</p>
        <p>No pressure though! But if you're curious, click below.</p>
        <a href="#" style="color: #e74c3c;">Heck yeah, tell me more!</a>
        <p>Later,<br/>{product.get('name', 'Team')} 🚀</p>
    </body>
    </html>""",

        Tone.PERSUASIVE: f"""<html>
    <body style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto;">
        <h3>{subject_map[Tone.PERSUASIVE]}</h3>
        <p>{audience.get('name', 'Friend')},</p>
        <p>Time is running out to optimize your {objective.value} results. {product.get('name', 'Our solution')} is designed specifically to help you overcome the exact challenges you're facing.</p>
        <p>With our proven approach, you'll see measurable improvements in <strong>as little as 30 days</strong>.</p>
        <a href="#" style="background: #2c3e80; color: white; padding: 12px 24px; text-decoration: none; border-radius: 25px; font-weight: bold;">Secure Your Spot</a>
        <p>This offer ends soon - don't wait!</p>
        <p>Best regards,<br/>{product.get('name', 'Team')}</p>
    </body>
    </html>"""
    }

    subject = subject_map.get(tone, subject_map[Tone.PROFESSIONAL])
    body = body_map.get(tone, body_map[Tone.PROFESSIONAL])

    # Generate A/B subject variants
    ab_variants = [
        f"🚀 Quick question about {objective.value}",
        f"Discover {product.get('name', 'a better way')}",
        f"Last chance: {objective.value} optimization"
    ]

    return EmailDraft(
        tone=tone,
        subject=subject,
        body_html=body,
        subject_ab_variants=ab_variants
    )

def generate_whatsapp_message(product: dict, audience: dict, objective: Objective, tone: Tone) -> WhatsAppMessage:
    """Generate WhatsApp message templates"""
    tone_names = {
        Tone.PROFESSIONAL: "Professional",
        Tone.EMOTIONAL: "Story",
        Tone.HUMOROUS: "Fun",
        Tone.PERSUASIVE: "Urgent"
    }

    tone_name = tone_names.get(tone, "Informational")

    short_msg = f"""🚀 {product.get('name', 'amazing opportunity')} is here!

Revolutionize your {objective.value} with our innovative solution. Designed for {audience.get('age_range', 'you')}.

💡 Quick benefit: {product.get('usp', ['Better results'])[0] if product.get('usp') else 'Better results'}

Reply YES to learn more!"""

    long_msg = f"""🎯 {product.get('name', 'New Opportunity Alert!')}

Hi {audience.get('name', 'there')}!

We understand you've been looking for better ways to achieve {objective.value}. Great news - we've developed a solution designed just for you.

{product.get('description', 'Our platform helps you achieve your goals faster with measurable results.')}

🎯 Why choose us?
• Faster results than traditional methods
• Easy to get started - no technical skills needed
• Support every step of the way

Ready to transform your {objective.value}? Just reply to this message or click the link below!

[Learn More]"""

    return WhatsAppMessage(
        tone=tone,
        short_format=short_msg,
        long_format=long_msg
    )

def generate_video_script(product: dict, audience: dict, objective: Objective, tone: Tone, duration: int = 30) -> VideoScript:
    """Generate video advertisement script"""
    scenes = []

    # Determine scene count based on duration
    scene_count = max(2, duration // 10)
    scene_duration = duration / scene_count

    tone_hooks = {
        Tone.PROFESSIONAL: "Data-driven opening focusing on efficiency and results",
        Tone.EMOTIONAL: "Story-driven opening focusing on transformation and journey",
        Tone.HUMOROUS: "Funny opening playing on common pain points lightly",
        Tone.PERSUASIVE: "Urgency-focused opening with FOMO element"
    }

    hook = tone_hooks.get(tone, "Results-focused opening")

    for i in range(scene_count):
        start_min = i * scene_duration
        end_min = min((i + 1) * scene_duration, duration)

        scene = VideoScene(
            scene_number=f"Scene {i+1}",
            time_range=f"{start_min:.0f}s - {end_min:.0f}s",
            visual_description=f"Visual description for scene {i+1}: {product.get('name', 'product')} featured in relevant context",
            on_screen_text=f"On-screen text for scene {i+1}",
            voiceover=f"Voiceover dialogue emphasizing {hook} - segment {i+1}",
            sound_effect=f"Background sound effect for scene {i+1}"
        )
        scenes.append(scene)

    # CTA scene
    cta_scene = VideoScene(
        scene_number="CTA",
        time_range=f"{duration - 5}s - {duration}s",
        visual_description=f"Final frame with CTA and QR code for {product.get('name', 'our offer')}",
        on_screen_text=f"Call to Action: Visit us or scan for more info",
        voiceover="Clear call to action emphasizing next steps",
        sound_effect="Upbeat or inspiring audio cue"
    )

    return VideoScript(
        duration=duration,
        scenes=scenes,
        cta_scene=cta_scene,
        summary=f"Complete {duration}s video script with {scene_count} scenes + CTA"
    )

def recommend_channels(objective: Objective, budget: float, audience: dict) -> List[ChannelRecommendation]:
    """Recommend marketing channels based on objective, budget, and audience"""
    age = audience.get("age_range", "25-45")
    interests = audience.get("interests", ["business"])

    channels = []

    # TikTok/Reels for younger audiences
    if age in ["13-17", "18-24"] or any("tiktok" in i.lower() or "reels" in i.lower() for i in interests):
        cost_per_impression = max(0.3, budget * 0.1 / 10000)
        reach = int(budget * 500)
        clicks = int(budget * 50)
        conversions = int(budget * 5)
        allocation = min(30, 15 + int(budget / 1000))

        channels.append(ChannelRecommendation(
            channel="TikTok / Instagram Reels",
            allocation_percentage=round(allocation, 1),
            estimated_reach=reach,
            estimated_clicks=clicks,
            estimated_conversions=conversions,
            cost_per_impression=round(cost_per_impression, 4),
            reasoning="Gen Z audience active on short-form video content"
        ))

    # LinkedIn for B2B
    if "B2B" in str(interests).upper() or objective == Objective.LEADS:
        cost_per_impression = round(budget * 0.001, 4)
        reach = int(budget * 200)
        clicks = int(budget * 20)
        conversions = int(budget * 3)
        allocation = min(25, 20 + int(budget / 2000))

        channels.append(ChannelRecommendation(
            channel="LinkedIn Ads",
            allocation_percentage=round(allocation, 1),
            estimated_reach=reach,
            estimated_clicks=clicks,
            estimated_conversions=conversions,
            cost_per_impression=cost_per_impression,
            reasoning="B2B professional audience targeting"
        ))

    # Facebook/Instagram (always included)
    cost_per_impression = round(budget * 0.0008, 4)
    reach = int(budget * 300)
    clicks = int(budget * 35)
    conversions = int(budget * 4)
    allocation = min(30, 10 + int(budget / 5000))

    channels.append(ChannelRecommendation(
        channel="Facebook / Instagram Ads",
        allocation_percentage=round(allocation, 1),
        estimated_reach=reach,
        estimated_clicks=clicks,
        estimated_conversions=conversions,
        cost_per_impression=cost_per_impression,
        reasoning="Broadest reach across demographics"
    ))

    # Email marketing
    cost_per_impression = round(budget * 0.0003, 4)
    reach = int(budget * 100)
    clicks = int(budget * 15)
    conversions = int(budget * 2)
    allocation = min(15, 5 + int(budget / 10000))

    channels.append(ChannelRecommendation(
        channel="Email Marketing",
        allocation_percentage=round(allocation, 1),
        estimated_reach=reach,
        estimated_clicks=clicks,
        estimated_conversions=conversions,
        cost_per_impression=cost_per_impression,
        reasoning="Direct nurture and retention channel"
    ))

    # Sort by allocation percentage descending
    channels.sort(key=lambda x: x.allocation_percentage, reverse=True)

    # Normalize allocations to total 100%
    total_allocation = sum(c.allocation_percentage for c in channels)
    if total_allocation > 0:
        for channel in channels:
            channel.allocation_percentage = round((channel.allocation_percentage / total_allocation) * 100, 1)

    # Ensure we have at least 3 channels
    while len(channels) < 3:
        channels.append(ChannelRecommendation(
            channel="Organic Social",
            allocation_percentage=round((100 - sum(c.allocation_percentage for c in channels)) / max(len(channels), 1), 1),
            estimated_reach=int(budget * 50),
            estimated_clicks=int(budget * 5),
            estimated_conversions=int(budget * 1),
            cost_per_impression=round(budget * 0.0001, 4),
            reasoning="Organic reach and community building"
        ))

    return channels[:5]  # Max 5 channels

def generate_campaign_report(report_data: dict) -> dict:
    """Generate comprehensive campaign report"""
    report_id = str(uuid.uuid4())

    channels = recommend_channels(
        report_data.get("objective", Objective.AWARENESS),
        report_data.get("budget", 5000),
        report_data.get("audience", {})
    )

    # Generate content calendar (30 days)
    from datetime import timedelta
    content_calendar = []
    base_date = datetime.now()

    tone = report_data.get("tone", Tone.PROFESSIONAL)
    product_name = report_data.get("product_name", "Our Product")

    for i in range(30):
        day = base_date + timedelta(days=i)
        day_of_week = day.strftime("%A")
        hour = "11am" if day_of_week in ["Tuesday", "Thursday"] else "9am"

        # Distribute content types
        content_types = ["promotional", "educational", "entertaining", "user_generated"]
        content_type = content_types[i % 4]

        content_calendar.append({
            "date": day.strftime("%Y-%m-%d"),
            "day": day_of_week,
            "platform": ["instagram", "linkedin", "facebook", "twitter"][i % 4],
            "content_type": content_type,
            "asset_type": ["image", "video", "carousel"][i % 3],
            "optimal_time": hour
        })

    # Build implementation checklist
    checklist = [
        "Finalize product messaging and slogans",
        "Create brand visual assets and imagery",
        "Set up tracking pixels and analytics",
        "Configure ad platform accounts",
        "Create content calendar and schedule posts",
        "Prepare email/WhatsApp automation sequences",
        "Setup video editing and post-production",
        "QA test all generated content",
        "Launch pilot campaign with 20% of budget",
        "Monitor performance and optimize weekly"
    ]

    report = {
        "report_id": report_id,
        "generated_at": datetime.now().isoformat(),
        "product_summary": f"{report_data.get('product_name', 'Product')} - {report_data.get('category', 'Category')}",
        "audience_summary": f"{report_data.get('age_range', 'Target')} - {', '.join(report_data.get('interests', ['business']))}",
        "creative_output": {
            "slogans_count": report_data.get("slogans_count", 10),
            "video_script_duration": report_data.get("video_duration", 30),
            "tone": report_data.get("tone")
        },
        "channel_strategy": [
            {
                "channel": c.channel,
                "allocation_percentage": c.allocation_percentage,
                "estimated_reach": c.estimated_reach,
                "estimated_clicks": c.estimated_clicks,
                "estimated_conversions": c.estimated_conversions,
                "cost_per_impression": c.cost_per_impression,
                "reasoning": c.reasoning
            }
            for c in channels
        ],
        "budget_allocation": {c.channel: c.allocation_percentage for c in channels},
        "content_calendar": content_calendar,
        "implementation_checklist": checklist
    }

    # Store in MongoDB
    try:
        campaigns_collection.insert_one({
            "report_id": report_id,
            "created_at": datetime.now(),
            "report_data": report
        })
    except Exception:
        pass  # Non-critical if DB fails

    return report

# Routes
@app.get("/")
async def root():
    return {"message": "AI Ad Campaign Generator API", "version": "2.0.0"}

@app.post("/api/products", response_model=ProductResponse)
async def create_product(product: ProductCreate):
    """Create a new product entry"""
    product_id = str(uuid.uuid4())
    now = datetime.utcnow()

    product_doc = {
        "id": product_id,
        "name": product.name,
        "description": product.description,
        "category": product.category,
        "usp": product.usp,
        "price_range": product.price_range,
        "brand_colors": product.brand_colors,
        "created_at": now,
        "updated_at": now
    }

    try:
        products_collection.insert_one(product_doc)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return ProductResponse(**product_doc)

@app.get("/api/products/{product_id}")
async def get_product(product_id: str):
    """Get product by ID"""
    product = products_collection.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@app.post("/api/audiences", response_model=AudienceResponse)
async def create_audience(audience: AudienceCreate):
    """Create a new audience persona"""
    audience_id = str(uuid.uuid4())
    now = datetime.utcnow()

    audience_doc = {
        "id": audience_id,
        "age_range": audience.age_range,
        "interests": audience.interests,
        "pain_points": audience.pain_points,
        "customer_category": audience.customer_category,
        "demographics": audience.demographics,
        "created_at": now,
        "updated_at": now
    }

    try:
        audiences_collection.insert_one(audience_doc)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return AudienceResponse(**audience_doc)

@app.get("/api/audiences/{audience_id}")
async def get_audience(audience_id: str):
    """Get audience by ID"""
    audience = audiences_collection.find_one({"id": audience_id})
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")
    return audience

@app.post("/api/campaigns", response_model=CampaignResponse)
async def create_campaign(campaign: CampaignCreate):
    """Create a new campaign"""
    campaign_id = str(uuid.uuid4())
    now = datetime.utcnow()

    # Validate product and audience exist
    product = products_collection.find_one({"id": campaign.product_id})
    audience = audiences_collection.find_one({"id": campaign.audience_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    campaign_doc = {
        "id": campaign_id,
        "campaign_id": campaign_id[:8],
        "product_id": campaign.product_id,
        "audience_id": campaign.audience_id,
        "objective": campaign.objective.value,
        "budget": campaign.budget,
        "tone": campaign.tone.value,
        "status": campaign.status,
        "created_at": now,
        "updated_at": now
    }

    try:
        campaigns_collection.insert_one(campaign_doc)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return CampaignResponse(**campaign_doc)

@app.get("/api/campaigns")
async def list_campaigns():
    """List all campaigns"""
    campaigns = list(campaigns_collection.find().sort("created_at", -1))
    return {"campaigns": campaigns, "total": len(campaigns)}

@app.get("/api/campaigns/{campaign_id}")
async def get_campaign(campaign_id: str):
    """Get campaign by ID"""
    campaign = campaigns_collection.find_one({"id": campaign_id})
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign

@app.post("/api/generate/slogans")
async def generate_slogans_endpoint(req: GenerationRequest):
    """Generate slogans for campaign"""
    product = products_collection.find_one({"id": req.product_id})
    audience = audiences_collection.find_one({"id": req.audience_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    slogans = generate_slogans(
        {"name": product["name"], "description": product["description"]},
        {"age_range": audience["age_range"], "interests": audience.get("interests", ["growth"])},
        req.objective,
        req.tone,
        req.count
    )

    content_key = f"slogans_{req.product_id}_{req.audience_id}_{uuid.uuid4()}"
    generated_content[content_key] = {
        "type": "slogans",
        "data": [s.model_dump() for s in slogans],
        "created_at": datetime.utcnow()
    }

    return {"slogans": [s.model_dump() for s in slogans], "content_key": content_key}

@app.post("/api/generate/description")
async def generate_description_endpoint(req: GenerationRequest):
    """Generate product description"""
    product = products_collection.find_one({"id": req.product_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    description = generate_product_description(
        {"name": product["name"], "description": product["description"]},
        req.tone
    )

    return {"description": description, "product_name": product["name"]}

@app.post("/api/generate/social-caption")
async def generate_social_caption_endpoint(req: GenerationRequest):
    """Generate social media caption"""
    product = products_collection.find_one({"id": req.product_id})
    audience = audiences_collection.find_one({"id": req.audience_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    caption = generate_social_captions(
        {"name": product["name"], "description": product["description"]},
        {"age_range": audience["age_range"], "interests": audience.get("interests", ["business"]),
         "pain_points": audience.get("pain_points", [])},
        req.objective,
        req.tone,
        req.platform
    )

    return {"caption": caption.model_dump()}

@app.post("/api/generate/email-draft")
async def generate_email_draft_endpoint(req: GenerationRequest):
    """Generate email draft"""
    product = products_collection.find_one({"id": req.product_id})
    audience = audiences_collection.find_one({"id": req.audience_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    draft = generate_email_drafts(
        {"name": product["name"], "description": product["description"]},
        {"age_range": audience["age_range"], "interests": audience.get("interests", ["business"]),
         "pain_points": audience.get("pain_points", []), "name": audience.get("name", "Valued Customer")},
        req.objective,
        req.tone
    )

    return {"draft": draft.model_dump()}

@app.post("/api/generate/whatsapp-message")
async def generate_whatsapp_endpoint(req: GenerationRequest):
    """Generate WhatsApp message"""
    product = products_collection.find_one({"id": req.product_id})
    audience = audiences_collection.find_one({"id": req.audience_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    message = generate_whatsapp_message(
        {"name": product["name"], "description": product["description"], "usp": product.get("usp", [])},
        {"age_range": audience["age_range"], "name": audience.get("name", "there"), "pain_points": audience.get("pain_points", [])},
        req.objective,
        req.tone
    )

    return {"message": message.model_dump()}

@app.post("/api/generate/video-script")
async def generate_video_script_endpoint(req: GenerationRequest):
    """Generate video script"""
    product = products_collection.find_one({"id": req.product_id})
    audience = audiences_collection.find_one({"id": req.audience_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    script = generate_video_script(
        {"name": product["name"], "description": product["description"], "usp": product.get("usp", [])},
        {"age_range": audience["age_range"], "interests": audience.get("interests", ["business"]),
         "pain_points": audience.get("pain_points", [])},
        req.objective,
        req.tone,
        req.duration
    )

    content_key = f"video_{req.product_id}_{req.audience_id}_{uuid.uuid4()}"
    generated_content[content_key] = {
        "type": "video_script",
        "data": script.model_dump(),
        "created_at": datetime.utcnow()
    }

    return {"script": script.model_dump(), "content_key": content_key}

@app.post("/api/generate/channel-recommendations")
async def generate_channel_recommendations_endpoint(req: GenerationRequest):
    """Generate channel recommendations"""
    audience = audiences_collection.find_one({"id": req.audience_id})

    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    channels = recommend_channels(req.objective, req.budget, {
        "age_range": audience["age_range"],
        "interests": audience.get("interests", ["business"])
    })

    return {"channels": [c.model_dump() for c in channels]}

@app.post("/api/generate/full-campaign")
async def generate_full_campaign_endpoint(req: GenerationRequest):
    """Generate complete campaign with all content"""
    product = products_collection.find_one({"id": req.product_id})
    audience = audiences_collection.find_one({"id": req.audience_id})

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if not audience:
        raise HTTPException(status_code=404, detail="Audience not found")

    slogans_result = await generate_slogans_endpoint(req)

    social_results = {}
    for platform in ["instagram", "facebook", "linkedin", "twitter", "tiktok"]:
        req_copy = req.model_copy(update={"platform": platform})
        social_result = await generate_social_caption_endpoint(req_copy)
        social_results[platform] = social_result["caption"]

    email_result = await generate_email_draft_endpoint(req)
    whatsapp_result = await generate_whatsapp_endpoint(req)
    video_result = await generate_video_script_endpoint(req)
    channel_result = await generate_channel_recommendations_endpoint(req)

    report_data = {
        "product_name": product["name"],
        "category": product.get("category", "General"),
        "age_range": audience["age_range"],
        "interests": audience.get("interests", ["business"]),
        "objective": req.objective.value,
        "budget": req.budget,
        "tone": req.tone.value,
        "slogans_count": 10,
        "video_duration": req.duration
    }

    report = generate_campaign_report(report_data)

    campaign = {
        "product": {"name": product["name"], "description": product["description"], "category": product.get("category", "General")},
        "audience": {"age_range": audience["age_range"], "interests": audience.get("interests", ["business"]), "customer_category": audience.get("customer_category", "B2C")},
        "objective": req.objective.value,
        "budget": req.budget,
        "tone": req.tone.value,
        "slogans": slogans_result["slogans"],
        "social_captions": social_results,
        "email_draft": email_result["draft"],
        "whatsapp_message": whatsapp_result["message"],
        "video_script": video_result["script"],
        "channel_recommendations": channel_result["channels"],
        "campaign_report": report
    }

    return campaign

# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}

# Error handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "status_code": exc.status_code}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
