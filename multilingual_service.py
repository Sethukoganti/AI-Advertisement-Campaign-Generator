from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from app.core.errors import AppError
from app.providers.base import TextProvider

SUPPORTED_LANGUAGES: List[str] = [
    "English",
    "Telugu",
    "Hindi",
    "Tamil",
    "Kannada",
    "Malayalam",
    "Marathi",
    "Bengali",
    "Gujarati",
    "Punjabi",
    "Urdu",
    "French",
    "Spanish",
    "German",
    "Arabic",
]

RTL_LANGUAGES = {"Arabic", "Urdu"}


class TranslatedSocialItem(BaseModel):
    platform: str
    caption: str
    hashtags: List[str] = Field(default_factory=list)
    cta: str = ""


class TranslatedEmail(BaseModel):
    subject_lines: List[str] = Field(default_factory=list)
    preview_text: str = ""
    plain_text: str = ""
    html_body: str = ""


class TranslatedVideoScript(BaseModel):
    duration_target: int
    title: str
    hook: str
    voiceover_lines: List[str] = Field(default_factory=list)
    on_screen_texts: List[str] = Field(default_factory=list)


class CampaignTranslationOutput(BaseModel):
    language: str
    is_rtl: bool = False
    cultural_notes: str = ""
    slogans: List[str] = Field(default_factory=list)
    taglines: List[str] = Field(default_factory=list)
    poster_headlines: List[str] = Field(default_factory=list)
    calls_to_action: List[str] = Field(default_factory=list)
    descriptions: Dict[str, str] = Field(default_factory=dict)
    social_captions: List[TranslatedSocialItem] = Field(default_factory=list)
    email: TranslatedEmail = Field(default_factory=TranslatedEmail)
    whatsapp_messages: List[str] = Field(default_factory=list)
    video_scripts: List[TranslatedVideoScript] = Field(default_factory=list)
    executive_summary: str = ""


def validate_language(language: str) -> str:
    cleaned = (language or "").strip()
    for lang in SUPPORTED_LANGUAGES:
        if lang.lower() == cleaned.lower():
            return lang
    raise AppError(
        "UNSUPPORTED_LANGUAGE",
        f"Language '{language}' is not supported. Supported: {', '.join(SUPPORTED_LANGUAGES)}.",
        status_code=400,
    )


async def translate_campaign_content(
    provider: TextProvider,
    *,
    campaign: dict,
    target_language: str,
    sections: Optional[List[str]] = None,
) -> CampaignTranslationOutput:
    lang = validate_language(target_language)
    is_rtl = lang in RTL_LANGUAGES
    brief = campaign.get("brief", {})
    product = brief.get("product", {})
    outputs = campaign.get("outputs", {})

    if provider.provider_name == "mock":
        return _build_mock_translation(lang, is_rtl, product, outputs)

    system_prompt = (
        f"You are an expert native {lang} marketing copywriter and cultural localization specialist. "
        f"Localize the campaign into natural, idiomatic {lang} — adapt idioms and emotional resonance "
        "to the target culture rather than performing literal word-for-word translation. "
        "ALWAYS preserve brand names, product specifications, prices, and URLs verbatim. "
        "Return strict JSON matching the schema."
    )
    user_prompt = (
        f"Target Language: {lang} (RTL={is_rtl})\n"
        f"Sections requested: {', '.join(sections) if sections else 'all'}\n"
        f"Product: {product.get('name')} | Category: {product.get('category')} | "
        f"Price: {product.get('price') or 'N/A'} | USP: {product.get('usp')}\n"
        f"Original Slogans: {outputs.get('slogans', [])[:6]}\n"
        f"Original Descriptions: {outputs.get('descriptions', {})}\n"
        f"Original Social Posts: {outputs.get('social_posts', [])[:4]}\n"
        f"Original Email: {outputs.get('email', {})}\n"
        f"Original WhatsApp Drafts: {outputs.get('whatsapp_drafts', [])}\n"
        f"Original Video Scripts: {outputs.get('video_scripts', [])[:2]}\n"
        f"Original Executive Summary: {outputs.get('report_summary', {}).get('executive_summary', '')}"
    )

    result = await provider.generate_structured(system_prompt, user_prompt, CampaignTranslationOutput)
    result.language = lang
    result.is_rtl = is_rtl
    return result


def _build_mock_translation(
    lang: str,
    is_rtl: bool,
    product: dict,
    outputs: dict,
) -> CampaignTranslationOutput:
    name = product.get("name", "Atelier Product")
    usp = product.get("usp", "Crafted for everyday quality")
    price = product.get("price") or ""
    price_note = f" ({price})" if price else ""

    prefix_map = {
        "Telugu": "[తెలుగు స్థానికీకరణ]",
        "Hindi": "[हिंदी स्थानीयकरण]",
        "Tamil": "[தமிழ் உள்ளூர்மயமாக்கல்]",
        "Kannada": "[ಕನ್ನಡ ಸ್ಥಳೀಕರಣ]",
        "Malayalam": "[മലയാളം പ്രാദേശികവൽക്കരണം]",
        "Marathi": "[मराठी स्थानिकीकरण]",
        "Bengali": "[বাংলা স্থানীয়করণ]",
        "Gujarati": "[ગુજરાતી સ્થાનિકીકરણ]",
        "Punjabi": "[ਪੰਜਾਬੀ ਸਥਾਨੀਕਰਨ]",
        "Urdu": "[اردو مقامی ترجمہ]",
        "Arabic": "[توطين عربي]",
        "French": "[Adaptation FR]",
        "Spanish": "[Adaptación ES]",
        "German": "[Lokalisierung DE]",
        "English": "[Localized EN]",
    }
    tag = prefix_map.get(lang, f"[{lang}]")

    orig_slogans = outputs.get("slogans") or [f"{name} — {usp}"]
    slogans = [f"{tag} {s}" for s in orig_slogans[:5]]

    orig_desc = outputs.get("descriptions") or {}
    descriptions = {
        "short": f"{tag} {orig_desc.get('short', f'{name}{price_note}: {usp}')}",
        "medium": f"{tag} {orig_desc.get('medium', f'{name} delivers {usp}.')}",
        "promotional": f"{tag} {orig_desc.get('promotional', f'Discover {name}{price_note} today.')}",
    }

    social_captions = []
    for post in (outputs.get("social_posts") or [])[:4]:
        social_captions.append(
            TranslatedSocialItem(
                platform=post.get("platform", "Instagram"),
                caption=f"{tag} {post.get('caption', name)}",
                hashtags=post.get("hashtags", []),
                cta=f"{tag} {post.get('cta', 'Shop Now')}",
            )
        )

    orig_email = outputs.get("email") or {}
    email = TranslatedEmail(
        subject_lines=[f"{tag} {s}" for s in (orig_email.get("subject_lines") or [f"Introducing {name}"])],
        preview_text=f"{tag} {orig_email.get('preview_text', usp)}",
        plain_text=f"{tag} {orig_email.get('plain_text', f'Explore {name}{price_note}.')}",
        html_body=f"<p dir=\"{'rtl' if is_rtl else 'ltr'}\">{tag} {orig_email.get('plain_text', name)}</p>",
    )

    wa_msgs = [
        f"{tag} {w.get('message', name)}"
        for w in (outputs.get("whatsapp_drafts") or [{"message": f"Explore {name}{price_note}"}])
    ]

    scripts = []
    for vs in (outputs.get("video_scripts") or [])[:2]:
        scripts.append(
            TranslatedVideoScript(
                duration_target=vs.get("duration_target", 15),
                title=f"{tag} {vs.get('title', 'Promo Script')}",
                hook=f"{tag} {vs.get('hook', name)}",
                voiceover_lines=[f"{tag} {sc.get('voiceover', '')}" for sc in vs.get("scenes", [])],
                on_screen_texts=[f"{tag} {sc.get('on_screen_text', '')}" for sc in vs.get("scenes", [])],
            )
        )

    return CampaignTranslationOutput(
        language=lang,
        is_rtl=is_rtl,
        cultural_notes=f"Mock localization preview for {lang}. Connect Gemini or Groq for native cultural adaptation.",
        slogans=slogans,
        taglines=[f"{tag} {usp}"],
        poster_headlines=[slogans[0]] if slogans else [f"{tag} {name}"],
        calls_to_action=[f"{tag} Shop Now", f"{tag} Learn More"],
        descriptions=descriptions,
        social_captions=social_captions,
        email=email,
        whatsapp_messages=wa_msgs,
        video_scripts=scripts,
        executive_summary=f"{tag} Localized campaign summary for {name}{price_note}.",
    )

