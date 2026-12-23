import io
import json
import zipfile
from pathlib import Path
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.calendar_service import export_calendar_csv, export_calendar_ics
from app.services.poster_compositor import render_poster_png


def _register_unicode_font() -> str:
    """Register a TTF font supporting the ₹ (INR) glyph for ReportLab PDFs."""
    candidates = [
        ("AtelierSans", "C:/Windows/Fonts/Nirmala.ttf"),
        ("AtelierSans", "C:/Windows/Fonts/arial.ttf"),
        ("AtelierSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for name, path in candidates:
        if Path(path).exists():
            try:
                if name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(name, path))
                return name
            except Exception:
                continue
    return "Helvetica"


def build_campaign_pdf(campaign: dict) -> bytes:
    buf = io.BytesIO()
    font_name = _register_unicode_font()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=campaign.get("title", "Atelier Campaign"))
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle("ATitle", parent=styles["Title"], fontName=font_name, fontSize=20)
    h2_style = ParagraphStyle("AH2", parent=styles["Heading2"], fontName=font_name, fontSize=13, spaceBefore=12)
    body_style = ParagraphStyle("ABody", parent=styles["Normal"], fontName=font_name, fontSize=10, leading=14)

    brief = campaign.get("brief", {})
    outputs = campaign.get("outputs", {})
    product = brief.get("product", {})
    obj = brief.get("objective_budget", {})
    currency = obj.get("currency", "INR")
    symbol = "₹" if currency == "INR" else f"{currency} "

    story = [
        Paragraph(f"Atelier Campaign Report: {campaign.get('title', '')}", title_style),
        Spacer(1, 8),
        Paragraph(f"Product: {product.get('name', '')} ({product.get('category', '')})", body_style),
        Paragraph(f"Objective: {obj.get('objective', '')} | Budget: {symbol}{obj.get('budget', 0):,.2f}", body_style),
        Spacer(1, 10),
    ]

    report_summary = outputs.get("report_summary", {})
    if report_summary.get("executive_summary"):
        story.append(Paragraph("Executive Summary", h2_style))
        story.append(Paragraph(report_summary["executive_summary"], body_style))

    slogans = outputs.get("slogans", [])
    if slogans:
        story.append(Paragraph("Slogans & Taglines", h2_style))
        for s in slogans[:10]:
            story.append(Paragraph(f"• {s}", body_style))

    budget = outputs.get("budget_plan", {})
    if budget.get("channels"):
        story.append(Paragraph("Budget Allocation (Deterministic)", h2_style))
        rows = [["Channel", "Share", f"Amount ({currency})", "Est. Clicks"]]
        for ch in budget["channels"]:
            clicks = ch.get("estimated_clicks_range", [0, 0])
            rows.append([ch["channel"], f"{ch['percentage']}%", f"{symbol}{ch['amount']:,.2f}", f"{clicks[0]}–{clicks[1]}"])
        tbl = Table(rows, hAlign="LEFT")
        tbl.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), font_name),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F6F1E7")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDD3C0")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]
            )
        )
        story.append(tbl)

    if report_summary.get("kpis"):
        story.append(Paragraph("Key Performance Indicators", h2_style))
        for k in report_summary["kpis"]:
            story.append(Paragraph(f"• {k}", body_style))

    if report_summary.get("risks_and_mitigations"):
        story.append(Paragraph("Risks & Mitigations", h2_style))
        for r in report_summary["risks_and_mitigations"]:
            story.append(Paragraph(f"• {r}", body_style))

    doc.build(story)
    return buf.getvalue()


def build_campaign_zip(
    campaign: dict,
    product_image_path: Optional[Path] = None,
    logo_image_path: Optional[Path] = None,
) -> bytes:
    buf = io.BytesIO()
    outputs = campaign.get("outputs", {})
    brief = campaign.get("brief", {})
    product_name = brief.get("product", {}).get("name", "Product")
    slogans: List[str] = outputs.get("slogans", [product_name])

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("report.pdf", build_campaign_pdf(campaign))
        zf.writestr("campaign_data.json", json.dumps(outputs, indent=2, ensure_ascii=False))

        events = outputs.get("calendar_events", [])
        zf.writestr("calendar.csv", export_calendar_csv(events))
        zf.writestr("calendar.ics", export_calendar_ics(events, campaign.get("title", "Atelier")))

        poster_png = render_poster_png(
            template_id="editorial_ivory",
            aspect_ratio="1:1",
            headline=slogans[0] if slogans else product_name,
            subheadline=brief.get("product", {}).get("usp", ""),
            cta_text="Shop Now",
            product_image_path=product_image_path,
            logo_image_path=logo_image_path,
        )
        zf.writestr("posters/poster_1x1.png", poster_png)

    return buf.getvalue()
