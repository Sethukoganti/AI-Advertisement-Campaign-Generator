import io
import json
import re
import zipfile
from html import escape
from pathlib import Path
from typing import Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

from app.services.calendar_service import export_calendar_csv, export_calendar_ics
from app.services.poster_compositor import ASPECT_SIZES, TEMPLATES, render_poster_png


def _register_unicode_font() -> str:
    candidates = [
        ("AtelierSans", "C:/Windows/Fonts/Nirmala.ttf"),
        ("AtelierSans", "C:/Windows/Fonts/arial.ttf"),
        ("AtelierSans", "C:/Windows/Fonts/segoeui.ttf"),
        ("AtelierSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ("AtelierSans", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
        ("AtelierSans", "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
    ]
    for name, font_path in candidates:
        if not Path(font_path).is_file():
            continue
        try:
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, font_path))
            return name
        except Exception:
            continue
    raise RuntimeError(
        "A TrueType font with the Indian rupee glyph is required to export PDF reports."
    )


def _safe(value: object) -> str:
    return escape(str(value if value is not None else ""), {'"': "&quot;", "'": "&#39;"}).replace(
        "\n", "<br/>"
    )


def _paragraph(value: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(_safe(value), style)


def _add_table(
    story: list,
    headers: List[str],
    rows: List[List[object]],
    font_name: str,
    body_style: ParagraphStyle,
    widths: Optional[List[float]] = None,
) -> None:
    if not rows:
        return
    data = [[_paragraph(value, body_style) for value in headers]]
    data.extend([[_paragraph(value, body_style) for value in row] for row in rows])
    table = LongTable(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F6F1E7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1C1A17")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDD3C0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(table)
    story.append(Spacer(1, 8))


def build_campaign_pdf(campaign: dict) -> bytes:
    buf = io.BytesIO()
    font_name = _register_unicode_font()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        title=str(campaign.get("title", "Atelier Campaign Report")),
        author="Atelier Campaign Studio",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AtelierTitle", parent=styles["Title"], fontName=font_name, fontSize=20, leading=25
    )
    h2_style = ParagraphStyle(
        "AtelierHeading", parent=styles["Heading2"], fontName=font_name, fontSize=13, spaceBefore=12
    )
    body_style = ParagraphStyle(
        "AtelierBody", parent=styles["Normal"], fontName=font_name, fontSize=9, leading=13
    )
    small_style = ParagraphStyle(
        "AtelierSmall", parent=body_style, fontSize=8, leading=11
    )

    brief = campaign.get("brief") or {}
    outputs = campaign.get("outputs") or {}
    product = brief.get("product") or {}
    audience = brief.get("audience") or {}
    objective = brief.get("objective_budget") or {}
    tone = brief.get("tone_language") or {}
    summary = outputs.get("report_summary") or {}
    budget = outputs.get("budget_plan") or {}
    currency = str(objective.get("currency", budget.get("currency", "INR")))
    currency_label = "₹" if currency.upper() == "INR" else f"{currency} "
    story = [
        _paragraph(campaign.get("title") or "Campaign Report", title_style),
        Spacer(1, 8),
        _paragraph(
            f"Product: {product.get('name', '')} | Category: {product.get('category', '')}",
            body_style,
        ),
        _paragraph(
            f"Objective: {objective.get('objective', '')} | Budget: {currency_label}"
            f"{float(objective.get('budget', budget.get('total_budget', 0)) or 0):,.2f} "
            f"| Duration: {objective.get('duration_days', budget.get('duration_days', ''))} days",
            body_style,
        ),
    ]
    story.append(_paragraph(f"Product description: {product.get('description', '')}", body_style))
    story.append(
        _paragraph(
            f"Provided features: {', '.join(product.get('features', [])) or 'Not specified'} | "
            f"Price: {product.get('price') or 'Not provided'} | "
            f"USP: {product.get('usp') or 'Not provided'} | "
            f"Website: {product.get('website') or 'Not provided'}",
            body_style,
        )
    )

    def section(title: str) -> None:
        story.append(_paragraph(title, h2_style))

    def add_items(items: object, style: ParagraphStyle = body_style) -> None:
        if not isinstance(items, list):
            return
        for item in items:
            story.append(_paragraph(f"- {item}", style))

    section("Executive Summary")
    story.append(_paragraph(summary.get("executive_summary") or "No executive summary is available yet.", body_style))

    section("Audience and Strategy")
    story.append(
        _paragraph(
            f"Location: {audience.get('location', 'Not specified')} | "
            f"Age groups: {', '.join(audience.get('age_groups', [])) or 'Not specified'}",
            body_style,
        )
    )
    story.append(
        _paragraph(
            f"Interests: {', '.join(audience.get('interests', [])) or 'Not specified'} | "
            f"Customer categories: {', '.join(audience.get('customer_categories', [])) or 'Not specified'}",
            body_style,
        )
    )
    story.append(_paragraph(f"Positioning: {outputs.get('positioning', 'Not generated')}", body_style))
    personas = outputs.get("personas", [])
    persona_rows = []
    strategies = outputs.get("persona_strategies", {})
    for persona in personas:
        persona_rows.append(
            [
                persona.get("name", ""),
                f"{persona.get('age_range', '')} | {persona.get('occupation', '')}",
                ", ".join(persona.get("motivations", [])),
                strategies.get(persona.get("name", ""), ""),
            ]
        )
    _add_table(
        story,
        ["Persona", "Profile", "Motivations", "Recommended Strategy"],
        persona_rows,
        font_name,
        small_style,
        [75, 95, 90, 185],
    )
    for persona in personas:
        if persona.get("pain_points") or persona.get("preferred_channels"):
            story.append(
                _paragraph(
                    f"{persona.get('name', 'Persona')} - Pain points: "
                    f"{', '.join(persona.get('pain_points', [])) or 'Not specified'}; "
                    f"preferred channels: {', '.join(persona.get('preferred_channels', [])) or 'Not specified'}",
                    small_style,
                )
            )

    section("Creative Content")
    section("Slogans and Taglines")
    add_items(outputs.get("slogans", []))
    descriptions = outputs.get("descriptions") or {}
    if descriptions:
        _add_table(
            story,
            ["Description Type", "Copy"],
            [[key.title(), value] for key, value in descriptions.items()],
            font_name,
            small_style,
            [85, 360],
        )
    _add_table(
        story,
        ["Angle", "Headline", "Hook and Body", "Call to Action"],
        [
            [
                item.get("angle_name", ""),
                item.get("headline", ""),
                f"{item.get('hook', '')}\n{item.get('body', '')}",
                item.get("cta", ""),
            ]
            for item in outputs.get("variations", [])
        ],
        font_name,
        small_style,
        [65, 90, 210, 80],
    )
    _add_table(
        story,
        ["Platform", "Caption", "Hashtags and CTA"],
        [
            [
                post.get("platform", ""),
                post.get("caption", ""),
                f"{' '.join(post.get('hashtags', []))}\n{post.get('cta', '')}",
            ]
            for post in outputs.get("social_posts", [])
        ],
        font_name,
        small_style,
        [65, 260, 120],
    )

    email = outputs.get("email") or {}
    if email:
        story.append(_paragraph(f"Email subjects: {' | '.join(email.get('subject_lines', []))}", body_style))
        story.append(_paragraph(f"Email preview: {email.get('preview_text', '')}", body_style))
        story.append(_paragraph(f"Plain-text email:\n{email.get('plain_text', '')}", small_style))
        story.append(_paragraph(f"HTML email source:\n{email.get('html_body', '')}", small_style))
    for draft in outputs.get("whatsapp_drafts", []):
        story.append(_paragraph(f"WhatsApp - {draft.get('label', 'Draft')}: {draft.get('message', '')}", body_style))

    for script in outputs.get("video_scripts", []):
        scene_rows = [
            [
                f"{scene.get('scene_number', '')} ({scene.get('duration_seconds', 0)}s)",
                scene.get("visual", ""),
                scene.get("voiceover", ""),
                scene.get("on_screen_text", ""),
            ]
            for scene in script.get("scenes", [])
        ]
        duration = sum(scene.get("duration_seconds", 0) for scene in script.get("scenes", []))
        story.append(
            _paragraph(
                f"Video: {script.get('title', '')} - Target {script.get('duration_target', 0)}s; "
                f"scene total {duration}s. Hook: {script.get('hook', '')}",
                body_style,
            )
        )
        _add_table(story, ["Scene", "Visual", "Voiceover", "On-screen text"], scene_rows, font_name, small_style)

    _add_table(
        story,
        ["Visual Concept", "Mood", "Composition", "Color Direction"],
        [
            [
                item.get("title", ""),
                item.get("mood", ""),
                item.get("composition", ""),
                item.get("color_direction", ""),
            ]
            for item in outputs.get("visual_concepts", [])
        ],
        font_name,
        small_style,
    )

    section("Recommended Channels")
    _add_table(
        story,
        ["Channel", "Priority", "Reason", "Recommended Format"],
        [
            [
                item.get("channel", ""),
                item.get("priority", ""),
                item.get("rationale", ""),
                item.get("recommended_format", ""),
            ]
            for item in outputs.get("channels", [])
        ],
        font_name,
        small_style,
        [65, 60, 210, 105],
    )

    section("Campaign Calendar")
    _add_table(
        story,
        ["Date", "Platform", "Phase", "Scheduled Content"],
        [
            [item.get("date", ""), item.get("platform", ""), item.get("phase", ""), item.get("title", "")]
            for item in outputs.get("calendar_events", [])
        ],
        font_name,
        small_style,
        [65, 75, 75, 220],
    )

    section("Budget and Planning Estimates")
    budget_rows = [
        [
            item.get("channel", ""),
            f"{item.get('percentage', 0)}%",
            f"{currency_label}{float(item.get('amount', 0) or 0):,.2f}",
            "-".join(str(value) for value in item.get("estimated_clicks_range", [])),
        ]
        for item in budget.get("channels", [])
    ]
    _add_table(
        story,
        ["Channel", "Allocation", f"Amount ({currency})", "Estimated Clicks"],
        budget_rows,
        font_name,
        small_style,
        [90, 70, 130, 150],
    )
    _add_table(
        story,
        ["Phase", "Allocation", f"Amount ({currency})"],
        [
            [
                item.get("phase", ""),
                f"{item.get('percentage', 0)}%",
                f"{currency_label}{float(item.get('amount', 0) or 0):,.2f}",
            ]
            for item in budget.get("phases", [])
        ],
        font_name,
        small_style,
        [235, 75, 130],
    )
    if budget:
        clicks = budget.get("estimated_total_clicks_range", [0, 0])
        reach = budget.get("estimated_reach_range", [0, 0])
        story.append(
            _paragraph(
                f"Estimated total clicks: {clicks[0]:,}-{clicks[1]:,}. "
                f"Estimated reach: {reach[0]:,}-{reach[1]:,}. "
                f"Daily average: {currency_label}{float(budget.get('daily_average', 0) or 0):,.2f}.",
                body_style,
            )
        )
        story.append(_paragraph(f"Assumptions: {budget.get('assumptions', 'Not supplied')}", small_style))

    section("Risks, Claims, and KPIs")
    if outputs.get("flagged_claims"):
        _add_table(
            story,
            ["Claim to Verify", "Location", "Reason"],
            [
                [item.get("phrase", ""), item.get("location", ""), item.get("reason", "")]
                for item in outputs.get("flagged_claims", [])
            ],
            font_name,
            small_style,
            [120, 85, 235],
        )
    else:
        story.append(_paragraph("No claims were flagged for additional proof review.", body_style))
    add_items(summary.get("risks_and_mitigations", []))
    story.append(_paragraph("Key Performance Indicators", body_style))
    add_items(summary.get("kpis", []))

    doc.build(story)
    return buf.getvalue()


def _archive_filename(value: object) -> str:
    name = Path(str(value or "asset")).name
    sanitized = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return sanitized or "asset"


def build_campaign_zip(
    campaign: dict,
    product_image_path: Optional[Path] = None,
    logo_image_path: Optional[Path] = None,
    campaign_assets: Optional[List[dict]] = None,
) -> bytes:
    buf = io.BytesIO()
    outputs = campaign.get("outputs") or {}
    brief = campaign.get("brief") or {}
    product = brief.get("product") or {}
    product_name = product.get("name", "Product")
    events = outputs.get("calendar_events", [])
    assets = campaign_assets or []

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("report.pdf", build_campaign_pdf(campaign))
        zf.writestr(
            "campaign_data.json",
            json.dumps({"title": campaign.get("title"), "brief": brief, "outputs": outputs}, indent=2, ensure_ascii=False),
        )
        zf.writestr("calendar.csv", export_calendar_csv(events))
        zf.writestr("calendar.ics", export_calendar_ics(events, campaign.get("title", "Atelier")))

        for asset in assets:
            path = Path(asset.get("storage_path", ""))
            if not path.is_file():
                continue
            asset_id = re.sub(r"[^A-Za-z0-9_-]", "", str(asset.get("id", "asset")))[:16] or "asset"
            filename = _archive_filename(asset.get("original_filename"))
            kind = _archive_filename(asset.get("kind", "asset"))
            zf.write(path, f"assets/{kind}_{asset_id}_{filename}")

        asset_path_by_id = {
            str(asset.get("id")): Path(asset.get("storage_path", ""))
            for asset in assets
            if asset.get("id") and asset.get("storage_path")
        }
        latest_ai_bg = next(
            (Path(asset.get("storage_path", "")) for asset in assets if asset.get("kind") == "ai_bg" and asset.get("storage_path")),
            None,
        )
        posters = outputs.get("posters") or [
            {
                "id": "poster-1",
                "template_id": "editorial_ivory",
                "aspect_ratio": "1:1",
                "headline": (outputs.get("slogans") or [product_name])[0],
                "subheadline": product.get("usp", ""),
                "cta_text": "Shop Now",
                "background_asset_id": None,
            }
        ]
        for index, poster in enumerate(posters, start=1):
            if not isinstance(poster, dict):
                continue
            template_id = poster.get("template_id", "editorial_ivory")
            if template_id not in TEMPLATES:
                template_id = "editorial_ivory"
            aspect_ratio = poster.get("aspect_ratio", "1:1")
            if aspect_ratio not in ASPECT_SIZES:
                aspect_ratio = "1:1"
            bg_id = poster.get("background_asset_id")
            bg_path = asset_path_by_id.get(str(bg_id)) if bg_id else None
            if bg_path is None and poster.get("image_source") == "ai_generated":
                bg_path = latest_ai_bg
            poster_png = render_poster_png(
                template_id=template_id,
                aspect_ratio=aspect_ratio,
                headline=poster.get("headline") or product_name,
                subheadline=poster.get("subheadline") or product.get("usp", ""),
                cta_text=poster.get("cta_text") or "Shop Now",
                product_image_path=product_image_path,
                logo_image_path=logo_image_path,
                background_image_path=bg_path if bg_path and bg_path.is_file() else None,
                show_product_overlay=bool(poster.get("show_product_overlay", True)),
                accent_override=poster.get("accent_override"),
                product_offset_x=poster.get("product_offset_x", 0.5),
                product_offset_y=poster.get("product_offset_y", 0.36),
            )
            poster_id = _archive_filename(poster.get("id", f"poster-{index}"))
            zf.writestr(f"posters/{index:02d}_{poster_id}.png", poster_png)

    return buf.getvalue()


def build_translation_pdf(campaign: dict, translation: dict) -> bytes:
    buf = io.BytesIO()
    font_name = _register_unicode_font()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TransTitle",
        parent=styles["Title"],
        fontName=font_name,
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1C1A17"),
    )
    h2_style = ParagraphStyle(
        "TransH2",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=13,
        leading=17,
        spaceBefore=12,
        spaceAfter=5,
        textColor=colors.HexColor("#7B2D26"),
    )
    body_style = ParagraphStyle(
        "TransBody",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#1C1A17"),
    )

    lang = translation.get("language", "Localized")
    story = [
        _paragraph(f"Atelier Localized Campaign Report — {lang}", title_style),
        _paragraph(campaign.get("title", "Campaign"), body_style),
        Spacer(1, 10),
    ]

    if translation.get("executive_summary"):
        story.append(_paragraph("Executive Summary", h2_style))
        story.append(_paragraph(translation["executive_summary"], body_style))

    if translation.get("cultural_notes"):
        story.append(_paragraph("Cultural Localization Notes", h2_style))
        story.append(_paragraph(translation["cultural_notes"], body_style))

    if translation.get("slogans"):
        story.append(_paragraph("Localized Slogans", h2_style))
        for s in translation["slogans"]:
            story.append(_paragraph(f"• {s}", body_style))

    if translation.get("descriptions"):
        story.append(_paragraph("Localized Descriptions", h2_style))
        for k, v in translation["descriptions"].items():
            story.append(_paragraph(f"<b>{k.title()}:</b> {v}", body_style))

    if translation.get("social_captions"):
        story.append(_paragraph("Social Captions", h2_style))
        rows = [
            [c.get("platform", ""), c.get("caption", ""), c.get("cta", "")]
            for c in translation["social_captions"]
        ]
        _add_table(story, ["Platform", "Caption", "CTA"], rows, font_name, body_style, widths=[90, 320, 110])

    if translation.get("whatsapp_messages"):
        story.append(_paragraph("WhatsApp Messages", h2_style))
        for m in translation["whatsapp_messages"]:
            story.append(_paragraph(f"• {m}", body_style))

    doc.build(story)
    return buf.getvalue()
