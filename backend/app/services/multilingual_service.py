from typing import Dict, List, Optional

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
        f"Translate and culturally adapt ALL slogans, taglines, poster headlines, calls to action, "
        f"descriptions, social captions, email subject/body, WhatsApp messages, video voiceovers, and executive summary "
        f"into natural, idiomatic {lang} written in {lang}'s native script (e.g., Telugu script for Telugu, "
        f"Devanagari for Hindi/Marathi, Tamil script for Tamil, Arabic script for Arabic/Urdu, etc.). "
        "Do NOT leave sentences in English. Preserve ONLY brand/product names, prices, and URLs verbatim. "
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

    sample_copy_map = {
        "Telugu": (f"{name}తో మీ రోజును మరింత ప్రత్యేకంగా మార్చుకోండి", f"{name}{price_note} — {usp}. ఇప్పుడే కొనుగోలు చేయండి.", "ఇప్పుడే కొనండి"),
        "Hindi": (f"{name} के साथ हर पल को खास बनाएं", f"{name}{price_note} — {usp}। अभी ऑर्डर करें।", "अभी खरीदें"),
        "Tamil": (f"{name} உடன் உங்கள் நாளை சிறப்பாக்குங்கள்", f"{name}{price_note} — {usp}. இன்றே வாங்குங்கள்.", "இப்போது வாங்கவும்"),
        "Kannada": (f"{name} ನೊಂದಿಗೆ ನಿಮ್ಮ ದಿನವನ್ನು ವಿಶೇಷವಾಗಿಸಿ", f"{name}{price_note} — {usp}. ಈಗಲೇ ಖರೀದಿಸಿ.", "ಈಗಲೇ ಖರೀದಿಸಿ"),
        "Malayalam": (f"{name} ഉപയോഗിച്ച് നിങ്ങളുടെ ദിവസം മികച്ചതാക്കൂ", f"{name}{price_note} — {usp}. ഇപ്പോൾ തന്നെ വാങ്ങൂ.", "ഇപ്പോൾ വാങ്ങുക"),
        "Marathi": (f"{name} सोबत तुमचा प्रत्येक दिवस खास बनवा", f"{name}{price_note} — {usp}. आजच खरेदी करा.", "आता खरेदी करा"),
        "Bengali": (f"{name}-এর সাথে আপনার দিনটি আরও সুন্দর করুন", f"{name}{price_note} — {usp}। আজই অর্ডার করুন।", "এখনই কিনুন"),
        "Gujarati": (f"{name} સાથે તમારા દિવસને ખાસ બનાવો", f"{name}{price_note} — {usp}. આજે જ ખરીદો.", "હમણાં ખરીદો"),
        "Punjabi": (f"{name} ਨਾਲ ਆਪਣੇ ਦਿਨ ਨੂੰ ਖਾਸ ਬਣਾਓ", f"{name}{price_note} — {usp}। ਹੁਣੇ ਖਰੀਦੋ।", "ਹੁਣੇ ਖਰੀਦੋ"),
        "Urdu": (f"{name} کے ساتھ اپنے دن کو خاص بنائیں", f"{name}{price_note} — {usp}۔ ابھی آرڈر کریں۔", "ابھی خریدیں"),
        "Arabic": (f"اجعل يومك مميزاً مع {name}", f"{name}{price_note} — {usp}. اطلب الآن.", "تسوق الآن"),
        "French": (f"Sublimez votre quotidien avec {name}", f"{name}{price_note} — {usp}. Découvrez-le aujourd'hui.", "Acheter maintenant"),
        "Spanish": (f"Haz especial cada día con {name}", f"{name}{price_note} — {usp}. Descúbrelo hoy.", "Comprar ahora"),
        "German": (f"Machen Sie Ihren Alltag besonders mit {name}", f"{name}{price_note} — {usp}. Jetzt entdecken.", "Jetzt kaufen"),
        "English": (f"Elevate your everyday with {name}", f"{name}{price_note} — {usp}. Explore today.", "Shop Now"),
    }
    native_slogan, native_desc, native_cta = sample_copy_map.get(
        lang, (f"{tag} {name}", f"{tag} {usp}", "Shop Now")
    )

    orig_slogans = outputs.get("slogans") or [f"{name} — {usp}"]
    slogans = [native_slogan] + [f"{tag} {s}" for s in orig_slogans[:3]]

    descriptions = {
        "short": native_desc,
        "medium": f"{native_desc} ({tag})",
        "promotional": f"{native_slogan} — {native_desc}",
    }

    social_captions = []
    for post in (outputs.get("social_posts") or [{"platform": "Instagram", "caption": native_desc, "hashtags": []}] )[:4]:
        social_captions.append(
            TranslatedSocialItem(
                platform=post.get("platform", "Instagram"),
                caption=f"{native_slogan}\n{native_desc}",
                hashtags=post.get("hashtags", []),
                cta=native_cta,
            )
        )

    orig_email = outputs.get("email") or {}
    email = TranslatedEmail(
        subject_lines=[native_slogan, f"{tag} {name}"],
        preview_text=native_desc,
        plain_text=f"{native_slogan}\n\n{native_desc}",
        html_body=f"<p dir=\"{'rtl' if is_rtl else 'ltr'}\"><strong>{native_slogan}</strong><br/>{native_desc}</p>",
    )

    wa_msgs = [
        f"{native_slogan} — {native_desc}",
        f"{native_cta}: {name}{price_note}",
    ]

    scripts = []
    for vs in (outputs.get("video_scripts") or [])[:2]:
        scripts.append(
            TranslatedVideoScript(
                duration_target=vs.get("duration_target", 15),
                title=f"{tag} {vs.get('title', 'Promo Script')}",
                hook=native_slogan,
                voiceover_lines=[native_slogan, native_desc, native_cta],
                on_screen_texts=[native_slogan, native_cta],
            )
        )

    return CampaignTranslationOutput(
        language=lang,
        is_rtl=is_rtl,
        cultural_notes=f"Offline mock preview for {lang}. Active AI provider (Groq/Gemini) generates full native cultural adaptation.",
        slogans=slogans,
        taglines=[native_slogan],
        poster_headlines=[native_slogan],
        calls_to_action=[native_cta],
        descriptions=descriptions,
        social_captions=social_captions,
        email=email,
        whatsapp_messages=wa_msgs,
        video_scripts=scripts,
        executive_summary=f"{native_slogan} — {native_desc}",
    )
