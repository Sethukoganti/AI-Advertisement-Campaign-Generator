from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.providers.base import TextProvider

# Verified fixed-date and known year-specific major festival dates.
# For lunar/variable occasions outside verified years, users confirm the date explicitly.
FESTIVAL_CATALOG: List[Dict[str, object]] = [
    {"id": "diwali", "name": "Diwali", "region": "India", "verified_dates": {"2025": "2025-10-20", "2026": "2026-11-08", "2027": "2027-10-29"}},
    {"id": "sankranti", "name": "Sankranti", "region": "India", "verified_dates": {"2025": "2025-01-14", "2026": "2026-01-14", "2027": "2027-01-15"}},
    {"id": "pongal", "name": "Pongal", "region": "South India", "verified_dates": {"2025": "2025-01-14", "2026": "2026-01-15", "2027": "2027-01-15"}},
    {"id": "ugadi", "name": "Ugadi", "region": "Andhra Pradesh / Telangana / Karnataka", "verified_dates": {"2025": "2025-03-30", "2026": "2026-03-19", "2027": "2027-04-07"}},
    {"id": "holi", "name": "Holi", "region": "India", "verified_dates": {"2025": "2025-03-14", "2026": "2026-03-04", "2027": "2027-03-22"}},
    {"id": "dussehra", "name": "Dussehra", "region": "India", "verified_dates": {"2025": "2025-10-02", "2026": "2026-10-20", "2027": "2027-10-10"}},
    {"id": "ganesh_chaturthi", "name": "Ganesh Chaturthi", "region": "India", "verified_dates": {"2025": "2025-08-27", "2026": "2026-09-14", "2027": "2027-09-04"}},
    {"id": "onam", "name": "Onam", "region": "Kerala", "verified_dates": {"2025": "2025-09-05", "2026": "2026-08-26", "2027": "2027-09-12"}},
    {"id": "raksha_bandhan", "name": "Raksha Bandhan", "region": "India", "verified_dates": {"2025": "2025-08-09", "2026": "2026-08-28", "2027": "2027-08-17"}},
    {"id": "christmas", "name": "Christmas", "region": "Global", "verified_dates": {"2025": "2025-12-25", "2026": "2026-12-25", "2027": "2027-12-25"}},
    {"id": "eid", "name": "Eid", "region": "Global (lunar sighting dependent)", "verified_dates": {}},
    {"id": "new_year", "name": "New Year", "region": "Global", "verified_dates": {"2025": "2025-01-01", "2026": "2026-01-01", "2027": "2027-01-01"}},
    {"id": "independence_day", "name": "Independence Day", "region": "India", "verified_dates": {"2025": "2025-08-15", "2026": "2026-08-15", "2027": "2027-08-15"}},
    {"id": "republic_day", "name": "Republic Day", "region": "India", "verified_dates": {"2025": "2025-01-26", "2026": "2026-01-26", "2027": "2027-01-26"}},
    {"id": "valentines_day", "name": "Valentine's Day", "region": "Global", "verified_dates": {"2025": "2025-02-14", "2026": "2026-02-14", "2027": "2027-02-14"}},
    {"id": "black_friday", "name": "Black Friday", "region": "Global", "verified_dates": {"2025": "2025-11-28", "2026": "2026-11-27", "2027": "2027-11-26"}},
    {"id": "mothers_day", "name": "Mother's Day", "region": "Global", "verified_dates": {"2025": "2025-05-11", "2026": "2026-05-10", "2027": "2027-05-09"}},
    {"id": "fathers_day", "name": "Father's Day", "region": "Global", "verified_dates": {"2025": "2025-06-15", "2026": "2026-06-21", "2027": "2027-06-20"}},
    {"id": "custom", "name": "Custom Occasion", "region": "Custom", "verified_dates": {}},
]

FESTIVAL_BY_ID = {f["id"]: f for f in FESTIVAL_CATALOG}


class FestivalScheduleItem(BaseModel):
    day_offset: int
    phase: str
    channel: str
    title: str
    action: str


class FestivalCampaignOutput(BaseModel):
    occasion_id: str
    occasion_name: str
    campaign_year: int
    occasion_date: str
    date_source: str
    region: str
    language: str
    slogans: List[str] = Field(default_factory=list)
    promotional_descriptions: List[str] = Field(default_factory=list)
    social_captions: List[str] = Field(default_factory=list)
    email_subject: str = ""
    email_body: str = ""
    whatsapp_promotions: List[str] = Field(default_factory=list)
    poster_prompts: List[str] = Field(default_factory=list)
    color_palette: List[str] = Field(default_factory=list)
    discount_ideas: List[str] = Field(default_factory=list)
    hashtags: List[str] = Field(default_factory=list)
    schedule: List[FestivalScheduleItem] = Field(default_factory=list)
    marketing_strategy: str = ""


def resolve_festival_date(
    occasion_id: str,
    year: int,
    confirmed_date: Optional[str],
) -> tuple[str, str]:
    if confirmed_date and confirmed_date.strip():
        return confirmed_date.strip(), "user_confirmed"
    entry = FESTIVAL_BY_ID.get(occasion_id)
    if entry:
        verified = entry.get("verified_dates", {})
        if isinstance(verified, dict) and str(year) in verified:
            return str(verified[str(year)]), "verified_calendar"
    raise AppError(
        "FESTIVAL_DATE_REQUIRED",
        f"No verified calendar date is stored for '{occasion_id}' in {year}. "
        "Please provide a user-confirmed occasion_date (YYYY-MM-DD).",
        status_code=400,
    )


async def generate_festival_campaign(
    provider: TextProvider,
    *,
    campaign: dict,
    occasion_id: str,
    custom_occasion_name: Optional[str],
    campaign_year: int,
    confirmed_date: Optional[str],
    region: str,
    language: str,
    promotional_offer: str,
    duration_days: int,
) -> FestivalCampaignOutput:
    if occasion_id not in FESTIVAL_BY_ID:
        raise AppError("INVALID_OCCASION", f"Unsupported occasion '{occasion_id}'.", status_code=400)

    occasion_date, date_source = resolve_festival_date(occasion_id, campaign_year, confirmed_date)
    occasion_name = (
        custom_occasion_name.strip()
        if occasion_id == "custom" and custom_occasion_name and custom_occasion_name.strip()
        else str(FESTIVAL_BY_ID[occasion_id]["name"])
    )

    brief = campaign.get("brief", {})
    product = brief.get("product", {})

    if provider.provider_name == "mock":
        return _build_mock_festival(
            occasion_id=occasion_id,
            occasion_name=occasion_name,
            campaign_year=campaign_year,
            occasion_date=occasion_date,
            date_source=date_source,
            region=region,
            language=language,
            product=product,
            promotional_offer=promotional_offer,
            duration_days=duration_days,
        )

    system_prompt = (
        "You are an expert seasonal & festival marketing strategist. "
        f"Create culturally authentic, respectful {occasion_name} campaign assets in {language} for {region}. "
        "Never invent festival dates; use the supplied occasion_date exactly. "
        "Return strict JSON matching the schema."
    )
    user_prompt = (
        f"Occasion: {occasion_name} (ID: {occasion_id})\n"
        f"Year: {campaign_year} | Date: {occasion_date} ({date_source})\n"
        f"Region: {region} | Language: {language} | Duration: {duration_days} days\n"
        f"Product: {product.get('name')} ({product.get('category')}) — USP: {product.get('usp')}\n"
        f"Price: {product.get('price') or 'N/A'} | Promotional Offer: {promotional_offer or 'Seasonal gifting bundle'}\n"
        f"Budget: {brief.get('objective_budget', {}).get('budget')} {brief.get('objective_budget', {}).get('currency', 'INR')}"
    )

    result = await provider.generate_structured(system_prompt, user_prompt, FestivalCampaignOutput)
    result.occasion_id = occasion_id
    result.occasion_name = occasion_name
    result.campaign_year = campaign_year
    result.occasion_date = occasion_date
    result.date_source = date_source
    result.region = region
    result.language = language
    return result


def _build_mock_festival(
    *,
    occasion_id: str,
    occasion_name: str,
    campaign_year: int,
    occasion_date: str,
    date_source: str,
    region: str,
    language: str,
    product: dict,
    promotional_offer: str,
    duration_days: int,
) -> FestivalCampaignOutput:
    pname = product.get("name", "Atelier Product")
    offer = promotional_offer or "Special Festive Offer"
    tag = occasion_name.replace(" ", "")
    return FestivalCampaignOutput(
        occasion_id=occasion_id,
        occasion_name=occasion_name,
        campaign_year=campaign_year,
        occasion_date=occasion_date,
        date_source=date_source,
        region=region,
        language=language,
        slogans=[
            f"Celebrate {occasion_name} with {pname}",
            f"{occasion_name} Gifting, Crafted to Last",
            f"Light Up {occasion_name} {campaign_year} — {offer}",
        ],
        promotional_descriptions=[
            f"This {occasion_name}, share the warmth of {pname} across {region}. Enjoy {offer} for a limited {duration_days}-day festive window.",
            f"Thoughtfully curated for {occasion_name} {campaign_year} ({occasion_date}) in {language}.",
        ],
        social_captions=[
            f"Festive moments deserve {pname}. Celebrate {occasion_name} with {offer}! #{tag} #Atelier",
            f"Looking for the ideal {occasion_name} gift in {region}? Explore {pname} today.",
        ],
        email_subject=f"{occasion_name} {campaign_year}: {offer} on {pname}",
        email_body=(
            f"Warm {occasion_name} wishes!\n\n"
            f"Celebrate {occasion_date} with {pname}. Take advantage of {offer} during our {duration_days}-day festive showcase."
        ),
        whatsapp_promotions=[
            f"Happy {occasion_name}! Explore {pname} with our {offer}. Reply to reserve yours.",
            f"Festive reminder for {occasion_name} ({occasion_date}): {pname} — {offer}.",
        ],
        poster_prompts=[
            f"Editorial {occasion_name} studio photography for {pname}, warm festive lighting, marigold and brass accents, clean lower third for typography, no text.",
            f"Minimalist festive plinth for {pname} inspired by {occasion_name} in {region}, soft evening glow, no embedded text.",
        ],
        color_palette=["#7B2D26", "#D4AF6A", "#F6F1E7", "#1C1A17"],
        discount_ideas=[
            f"{offer} on festive bundles",
            f"Complimentary {occasion_name} gift wrapping for orders before {occasion_date}",
            "Early-bird WhatsApp VIP access 48 hours before launch",
        ],
        hashtags=[f"#{tag}", f"#{tag}{campaign_year}", f"#{pname.replace(' ', '')}", "#FestiveCampaign"],
        schedule=[
            FestivalScheduleItem(day_offset=-7, phase="Teaser", channel="Instagram", title=f"{occasion_name} Sneak Peek", action="Publish teaser reel and countdown story"),
            FestivalScheduleItem(day_offset=-3, phase="Launch", channel="Email + WhatsApp", title="Early Festive Access", action=f"Send {offer} to subscribers"),
            FestivalScheduleItem(day_offset=0, phase="Peak", channel="Instagram + WhatsApp", title=f"{occasion_name} Day Greeting", action="Post festive greeting and hero offer"),
        ],
        marketing_strategy=(
            f"Run a {duration_days}-day {occasion_name} {campaign_year} campaign anchored on {occasion_date} "
            f"for {region} ({language}): 40% teaser/awareness, 45% peak festive conversion, 15% post-festival follow-up."
        ),
    )

