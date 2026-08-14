from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import mm
from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
import re
from xml.sax.saxutils import escape


def _value(value) -> str:
    return escape(str(value)) if value not in (None, "") else "N/A"


def _contract_link(url) -> str:
    if not url:
        return "N/A"
    safe_url = escape(str(url))
    return f'<link href="{safe_url}" color="#1D4ED8">{safe_url}</link>'


def _format_inr(amount: Decimal) -> str:
    rounded = str(int(amount.quantize(Decimal("1"))))
    if len(rounded) <= 3:
        return f"Rs. {rounded}"
    tail, head = rounded[-3:], rounded[:-3]
    groups = []
    while head:
        groups.append(head[-2:])
        head = head[:-2]
    return f"Rs. {','.join(reversed(groups))},{tail}"


def _estimated_budget(emd_text) -> str:
    """Estimate budget only when the document gives EMD but no budget value."""
    if not emd_text:
        return "N/A"
    match = re.search(
        r"\bEMD(?:\s+Amount)?\s*(?:is|:)?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+(?:\.\d{1,2})?)",
        str(emd_text),
        flags=re.IGNORECASE,
    )
    if not match:
        return "N/A"
    try:
        emd_amount = Decimal(match.group(1).replace(",", ""))
    except InvalidOperation:
        return "N/A"
    return f"{_format_inr(emd_amount * 50)} (estimated from EMD at 2%)"


LOGO_PATH = Path(__file__).resolve().parents[1] / "assets" / "mrgc-logo.jpeg"


def _draw_summary_branding(canvas, doc) -> None:
    """Draw a restrained MRGC identity on every summary page."""
    width, height = A4
    canvas.saveState()
    if LOGO_PATH.exists():
        canvas.drawImage(str(LOGO_PATH), 18 * mm, height - 20 * mm, width=13 * mm, height=13 * mm, preserveAspectRatio=True, mask="auto")
    canvas.setFont("Helvetica-Bold", 9)
    canvas.setFillColor(colors.HexColor("#1F2937"))
    canvas.drawRightString(width - 18 * mm, height - 12 * mm, "M R Global Consultants")

    canvas.setFillColor(colors.HexColor("#D6A51D"))
    try:
        canvas.setFillAlpha(0.10)
    except AttributeError:
        pass
    canvas.setFont("Helvetica-Bold", 24)
    canvas.translate(width / 2, height / 2)
    canvas.rotate(35)
    canvas.drawCentredString(0, 0, "M R GLOBAL CONSULTANTS")
    canvas.restoreState()

    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D1D5DB"))
    canvas.line(18 * mm, 16 * mm, width - 18 * mm, 16 * mm)
    canvas.setFillColor(colors.HexColor("#4B5563"))
    canvas.setFont("Helvetica", 7)
    generated = datetime.now().astimezone().strftime("%d-%m-%Y %H:%M %Z")
    canvas.drawString(18 * mm, 11 * mm, "Computer-generated tender summary by M R Global Consultants. Refer to the original bid document for official terms.")
    canvas.drawRightString(width - 18 * mm, 7 * mm, f"Generated: {generated} | Page {doc.page}")
    canvas.restoreState()

def generate_tenders_pdf(tenders: list) -> BytesIO:
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    title = Paragraph("Tender Alert Report", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 12))

    for t in tenders:
        story.append(Paragraph(t.get("title") or "Untitled Tender", styles['Heading3']))
        details = f"""
<b>Department:</b> {t.get('department') or 'N/A'}<br/>
<b>Deadline:</b> {t.get('deadline') or 'N/A'}<br/>
<b>Location:</b> {t.get('location') or 'N/A'}<br/>
<b>Reference No:</b> {t.get('reference_number') or 'N/A'}<br/>
<b>View Tender:</b> <link href="{t.get('source_url')}" color="blue">{t.get('source_url')}</link><br/>
"""
        story.append(Paragraph(details, styles['Normal']))
        story.append(Spacer(1, 10))

    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_tender_summary_pdf(tender: dict) -> BytesIO:
    """Create a title-first, downloadable summary for one tender."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=28 * mm, bottomMargin=23 * mm, leftMargin=18 * mm, rightMargin=18 * mm)
    styles = getSampleStyleSheet()
    story = [Paragraph("Tender Summary", styles["Title"]), Spacer(1, 12)]

    story.append(Paragraph(_value(tender.get("title")), styles["Heading2"]))
    story.append(Spacer(1, 8))

    key_points = tender.get("key_points") or {}
    if not isinstance(key_points, dict):
        key_points = {}

    # GeM bid documents provide the authoritative identity fields.  Prefer those
    # parsed values so a PDF summary never substitutes a listing-page fallback.
    details = [
        ("Portal", tender.get("source_site")),
        ("Department", key_points.get("department_name") or tender.get("department")),
        ("Bid Number", key_points.get("bid_number") or tender.get("reference_number")),
        ("Ministry", key_points.get("ministry_name")),
        ("Item Category", key_points.get("item_category") or tender.get("description") or tender.get("title")),
        ("Contract Link", tender.get("source_url")),
    ]
    if key_points:
        value_or_emd = key_points.get("estimated_value_or_emd")
        details.extend([
            ("Bid End Date", key_points.get("bid_end_date")),
            ("Bid Opening Date", key_points.get("bid_opening_date")),
            ("Value / EMD", value_or_emd),
            ("Budget", key_points.get("budget") or _estimated_budget(value_or_emd)),
            ("Minimum Turnover", key_points.get("minimum_turnover_required")),
            ("Experience Required", key_points.get("experience_required")),
            ("Documents Required", ", ".join(key_points.get("documents_required") or [])),
            ("Eligibility Notes", key_points.get("key_eligibility_notes")),
            ("Important Clauses", key_points.get("important_clauses")),
        ])

    table_rows = []
    for label, value in details:
        rendered_value = _contract_link(value) if label == "Contract Link" else _value(value)
        table_rows.append([
            Paragraph(f"<b>{escape(label)}</b>", styles["BodyText"]),
            Paragraph(rendered_value, styles["BodyText"]),
        ])
    table = Table(table_rows, colWidths=[45 * mm, 125 * mm])
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    doc.build(story, onFirstPage=_draw_summary_branding, onLaterPages=_draw_summary_branding)
    buffer.seek(0)
    return buffer
