import ipaddress
import socket
from typing import Dict, List, Optional
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.providers.base import TextProvider

MAX_FETCH_BYTES = 512 * 1024


class SwotAnalysis(BaseModel):
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    opportunities: List[str] = Field(default_factory=list)
    threats: List[str] = Field(default_factory=list)


class CompetitorComparisonRow(BaseModel):
    dimension: str
    your_campaign: str
    competitor: str
    gap_note: str


class CompetitorAnalysisReport(BaseModel):
    competitor_name: str
    supplied_facts: List[str] = Field(default_factory=list)
    retrieved_website_info: Optional[str] = None
    marketing_message: str
    target_audience: str
    brand_positioning: str
    advertising_tone: str
    visual_design: str
    unique_selling_proposition: str
    cta_strategy: str
    promotional_offers: str
    swot: SwotAnalysis
    comparison_table: List[CompetitorComparisonRow] = Field(default_factory=list)
    differentiation_recommendations: List[str] = Field(default_factory=list)
    suggested_campaign_improvements: List[str] = Field(default_factory=list)
    epistemic_note: str = (
        "Distinguishes user-supplied facts and retrieved public page text from AI-generated strategic interpretations. "
        "No competitor pricing, revenue, CTR, or market share figures are fabricated."
    )


def _validate_safe_public_url(url: str) -> str:
    cleaned = (url or "").strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise AppError("INVALID_URL", "Competitor URL must be a valid http(s) URL.", status_code=400)

    hostname = (parsed.hostname or "").lower()
    if hostname in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or hostname.endswith(".local"):
        raise AppError("UNSAFE_URL", "Local or internal hostnames are blocked.", status_code=400)

    try:
        infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise AppError("URL_RESOLUTION_FAILED", f"Could not resolve host '{hostname}'.", status_code=400) from exc

    for info in infos:
        ip_str = info[4][0]
        ip_obj = ipaddress.ip_address(ip_str)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
        ):
            raise AppError("UNSAFE_URL", "Private or internal IP addresses are blocked.", status_code=400)

    return cleaned


async def fetch_public_website_summary(url: str) -> str:
    safe_url = _validate_safe_public_url(url)
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
            resp = await client.get(
                safe_url,
                headers={"User-Agent": "AtelierBot/1.0 (+https://atelier.local)"},
            )
            if resp.is_redirect:
                raise AppError("UNSAFE_REDIRECT", "Redirects are disabled for competitor URL import.", status_code=400)
            if resp.status_code >= 400:
                raise AppError("URL_FETCH_FAILED", f"Website returned HTTP {resp.status_code}.", status_code=400)
            raw = resp.content[:MAX_FETCH_BYTES].decode("utf-8", errors="ignore")
            # Strip HTML tags lightly without extra dependencies
            import re
            text = re.sub(r"<script[\s\S]*?</script>", " ", raw, flags=re.IGNORECASE)
            text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.IGNORECASE)
            text = re.sub(r"<[^>]+>", " ", text)
            text = re.sub(r"\s+", " ", text).strip()
            return text[:2500]
    except AppError:
        raise
    except Exception as exc:
        raise AppError("URL_FETCH_FAILED", f"Unable to fetch URL: {str(exc)[:180]}", status_code=400) from exc


async def analyze_competitor(
    provider: TextProvider,
    *,
    competitor_name: str,
    product_description: str,
    ad_text: str,
    marketing_info: str = "",
    website_summary: Optional[str] = None,
    own_campaign: Optional[dict] = None,
) -> CompetitorAnalysisReport:
    supplied_facts = [
        f"Competitor: {competitor_name}",
        f"Product description: {product_description}" if product_description else "",
        f"Ad copy provided: {ad_text}" if ad_text else "",
        f"Marketing notes: {marketing_info}" if marketing_info else "",
    ]
    supplied_facts = [f for f in supplied_facts if f]

    if provider.provider_name == "mock":
        return _build_mock_competitor_report(
            competitor_name=competitor_name,
            supplied_facts=supplied_facts,
            website_summary=website_summary,
            own_campaign=own_campaign,
        )

    own_product = (own_campaign or {}).get("brief", {}).get("product", {})
    system_prompt = (
        "You are a competitive marketing strategist. Analyze the competitor based ONLY on supplied facts "
        "and retrieved website text. NEVER invent competitor prices, revenue, CTR, sales, or market share. "
        "Clearly separate supplied facts from AI-generated strategic interpretations. Return strict JSON."
    )
    user_prompt = (
        f"Supplied Facts:\n" + "\n".join(supplied_facts) + "\n\n"
        f"Retrieved Website Excerpt: {website_summary or 'None'}\n\n"
        f"Our Product for Comparison: {own_product.get('name', 'Our Brand')} — {own_product.get('usp', '')}"
    )
    report = await provider.generate_structured(system_prompt, user_prompt, CompetitorAnalysisReport)
    report.competitor_name = competitor_name
    report.supplied_facts = supplied_facts
    report.retrieved_website_info = website_summary
    return report


def _build_mock_competitor_report(
    *,
    competitor_name: str,
    supplied_facts: List[str],
    website_summary: Optional[str],
    own_campaign: Optional[dict],
) -> CompetitorAnalysisReport:
    own_name = (own_campaign or {}).get("brief", {}).get("product", {}).get("name", "Your Campaign")
    own_usp = (own_campaign or {}).get("brief", {}).get("product", {}).get("usp", "Craftsmanship & transparent value")
    return CompetitorAnalysisReport(
        competitor_name=competitor_name,
        supplied_facts=supplied_facts,
        retrieved_website_info=website_summary,
        marketing_message=f"AI interpretation: {competitor_name} emphasizes broad appeal based on supplied copy.",
        target_audience="General category buyers inferred from supplied messaging.",
        brand_positioning="Mainstream value positioning (inferred).",
        advertising_tone="Direct and promotional",
        visual_design="Standard product-first layout (upload visual for deeper critique).",
        unique_selling_proposition="Convenience and availability (inferred from supplied text).",
        cta_strategy="Action-oriented direct response.",
        promotional_offers="As stated in supplied copy; no unverified offers assumed.",
        swot=SwotAnalysis(
            strengths=["Clear category presence in supplied copy"],
            weaknesses=["Generic differentiation in headline"],
            opportunities=[f"{own_name} can stand out through specific proof and storytelling"],
            threats=["Price-led promotions if left uncountered"],
        ),
        comparison_table=[
            CompetitorComparisonRow(
                dimension="Core USP",
                your_campaign=own_usp,
                competitor="Broad category claim",
                gap_note="Lead with specific craftsmanship & proof points",
            ),
            CompetitorComparisonRow(
                dimension="Tone & Voice",
                your_campaign="Editorial, brand-consistent",
                competitor="Promotional",
                gap_note="Maintain premium visual consistency",
            ),
        ],
        differentiation_recommendations=[
            f"Highlight {own_name}'s specific USP ({own_usp}) in the first 5 words of social ads.",
            "Include transparent product specs and QR-linked proof cards.",
        ],
        suggested_campaign_improvements=[
            "Test a proof-led headline variant against a benefit-led variant in A/B Testing.",
        ],
    )

