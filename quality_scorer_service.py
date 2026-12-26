from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.providers.base import TextProvider

CATEGORY_WEIGHTS: Dict[str, float] = {
    "creativity": 0.10,
    "audience_relevance": 0.12,
    "brand_consistency": 0.10,
    "readability": 0.10,
    "emotional_appeal": 0.10,
    "cta_effectiveness": 0.12,
    "visual_hierarchy": 0.10,
    "product_clarity": 0.10,
    "platform_suitability": 0.08,
    "message_clarity": 0.08,
}

HEURISTIC_DISCLAIMER = (
    "Heuristic AI evaluation based on copy and creative structure — "
    "not a verified prediction of sales, CTR, or conversions."
)


class AdCategoryScores(BaseModel):
    creativity: int = Field(ge=0, le=100)
    audience_relevance: int = Field(ge=0, le=100)
    brand_consistency: int = Field(ge=0, le=100)
    readability: int = Field(ge=0, le=100)
    emotional_appeal: int = Field(ge=0, le=100)
    cta_effectiveness: int = Field(ge=0, le=100)
    visual_hierarchy: int = Field(ge=0, le=100)
    product_clarity: int = Field(ge=0, le=100)
    platform_suitability: int = Field(ge=0, le=100)
    message_clarity: int = Field(ge=0, le=100)


class AdQualityReport(BaseModel):
    overall_score: float = Field(ge=0, le=100)
    category_scores: AdCategoryScores
    weights: Dict[str, float] = Field(default_factory=lambda: dict(CATEGORY_WEIGHTS))
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    improvement_suggestions: List[str] = Field(default_factory=list)
    potential_misleading_claims: List[str] = Field(default_factory=list)
    accessibility_issues: List[str] = Field(default_factory=list)
    suggested_headline_improvements: List[str] = Field(default_factory=list)
    suggested_cta_improvements: List[str] = Field(default_factory=list)
    vision_notes: Optional[str] = None
    disclaimer: str = HEURISTIC_DISCLAIMER


class AdImprovementProposal(BaseModel):
    improved_headline: str
    improved_subheadline: str
    improved_cta: str
    improved_body: str
    rationale: str


def compute_weighted_overall_score(scores: AdCategoryScores) -> float:
    data = scores.model_dump()
    total = sum(data[k] * w for k, w in CATEGORY_WEIGHTS.items())
    return round(total, 1)


async def evaluate_advertisement(
    provider: TextProvider,
    *,
    campaign: dict,
    headline: str,
    body_copy: str,
    cta: str,
    platform: str = "Instagram",
    visual_notes: Optional[str] = None,
) -> AdQualityReport:
    brief = campaign.get("brief", {})
    product = brief.get("product", {})

    if provider.provider_name == "mock":
        return _build_mock_quality_report(
            product_name=product.get("name", "Product"),
            headline=headline,
            body_copy=body_copy,
            cta=cta,
            platform=platform,
            visual_notes=visual_notes,
        )

    system_prompt = (
        "You are a senior advertising creative director and accessibility auditor. "
        "Evaluate the advertisement copy and visual notes across the 10 scoring categories (0-100 each). "
        "Flag any unverified superlatives or potentially misleading claims, and note accessibility issues "
        "(contrast, text density, jargon). Return strict JSON matching the schema."
    )
    user_prompt = (
        f"Product: {product.get('name')} ({product.get('category')}) | USP: {product.get('usp')}\n"
        f"Platform: {platform}\n"
        f"Headline: {headline}\n"
        f"Body Copy: {body_copy}\n"
        f"CTA: {cta}\n"
        f"Visual / Creative Notes: {visual_notes or 'No visual image attached'}\n"
    )
    report = await provider.generate_structured(system_prompt, user_prompt, AdQualityReport)
    report.weights = dict(CATEGORY_WEIGHTS)
    report.overall_score = compute_weighted_overall_score(report.category_scores)
    report.disclaimer = HEURISTIC_DISCLAIMER
    if visual_notes and not report.vision_notes:
        report.vision_notes = visual_notes
    return report


async def generate_ad_improvements(
    provider: TextProvider,
    *,
    campaign: dict,
    headline: str,
    subheadline: str,
    body_copy: str,
    cta: str,
    weaknesses: List[str],
) -> AdImprovementProposal:
    product = campaign.get("brief", {}).get("product", {})
    if provider.provider_name == "mock":
        pname = product.get("name", "Product")
        usp = product.get("usp", "Crafted for everyday quality")
        return AdImprovementProposal(
            improved_headline=f"{pname}: {usp[:45]}",
            improved_subheadline=subheadline or f"Designed for lasting value in {product.get('category', 'everyday life')}",
            improved_cta="Explore Collection",
            improved_body=f"{body_copy}\n\nBacked by transparent quality details for {pname}.".strip(),
            rationale="Tightened headline clarity, anchored USP, and replaced generic CTA with a specific action.",
        )

    system_prompt = (
        "You are an expert ad copy optimizer. Improve the headline, subheadline, CTA, and body copy "
        "to address the listed weaknesses while preserving factual accuracy. Return strict JSON."
    )
    user_prompt = (
        f"Product: {product.get('name')} | USP: {product.get('usp')}\n"
        f"Current Headline: {headline}\n"
        f"Current Subheadline: {subheadline}\n"
        f"Current Body: {body_copy}\n"
        f"Current CTA: {cta}\n"
        f"Identified Weaknesses: {weaknesses}"
    )
    return await provider.generate_structured(system_prompt, user_prompt, AdImprovementProposal)


def _build_mock_quality_report(
    *,
    product_name: str,
    headline: str,
    body_copy: str,
    cta: str,
    platform: str,
    visual_notes: Optional[str],
) -> AdQualityReport:
    hl_len = len((headline or "").strip())
    body_len = len((body_copy or "").strip())
    cta_len = len((cta or "").strip())

    readability = 86 if 10 <= hl_len <= 70 else 68
    cta_score = 84 if 3 <= cta_len <= 24 else 65
    clarity = 85 if body_len >= 25 else 66
    scores = AdCategoryScores(
        creativity=78,
        audience_relevance=82,
        brand_consistency=84,
        readability=readability,
        emotional_appeal=76,
        cta_effectiveness=cta_score,
        visual_hierarchy=80 if visual_notes else 72,
        product_clarity=83,
        platform_suitability=81,
        message_clarity=clarity,
    )
    return AdQualityReport(
        overall_score=compute_weighted_overall_score(scores),
        category_scores=scores,
        strengths=[
            f"Clear product mention for {product_name} suited for {platform}.",
            "Concise call-to-action structure." if cta_len <= 24 else "Detailed call-to-action.",
        ],
        weaknesses=[
            "Could strengthen sensory or proof-based specificity in the opening line.",
            "No visual creative attached for contrast verification." if not visual_notes else "Ensure mobile-safe text margins.",
        ],
        improvement_suggestions=[
            "Lead with one concrete customer benefit in the first 6 words.",
            "Pair the headline with a high-contrast CTA button.",
        ],
        potential_misleading_claims=[],
        accessibility_issues=[
            "Verify >= 4.5:1 text contrast on poster overlays before publishing.",
        ],
        suggested_headline_improvements=[
            f"{product_name}: Built for Everyday Reliability",
            f"Upgrade Your Routine with {product_name}",
        ],
        suggested_cta_improvements=["Explore Now", "See Details"],
        vision_notes=visual_notes,
        disclaimer=HEURISTIC_DISCLAIMER,
    )

