"""Builds the Transfer Certificate PDF with ReportLab."""
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

INK = colors.HexColor("#1d2b53")
SEAL = colors.HexColor("#b3261e")

ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
        "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
        "Seventeen", "Eighteen", "Nineteen"]
TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def _below_100(n):
    return ONES[n] if n < 20 else (TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else ""))


def number_to_words(n):
    if n == 0:
        return "Zero"
    parts = []
    if n >= 1000:
        parts.append(ONES[n // 1000] + " Thousand")
        n %= 1000
    if n >= 100:
        parts.append(ONES[n // 100] + " Hundred")
        n %= 100
    if n:
        parts.append(_below_100(n))
    return " ".join(parts)


def date_to_words(iso):
    """'2012-05-14' -> 'Fourteenth May Two Thousand Twelve' style text."""
    try:
        d = datetime.strptime(iso, "%Y-%m-%d")
    except (TypeError, ValueError):
        return "-"
    return f"{number_to_words(d.day)} {MONTHS[d.month - 1]} {number_to_words(d.year)}"


def fmt_date(iso):
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d-%m-%Y")
    except (TypeError, ValueError):
        return "-"


def build_tc_pdf(record, school, duplicate=False):
    """Return a BytesIO containing the certificate PDF."""
    s = record["student"]
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setTitle(f"Transfer Certificate {record['tc_no']}")
    W, H = A4

    # Double border
    c.setStrokeColor(INK)
    c.setLineWidth(2.2)
    c.rect(10 * mm, 10 * mm, W - 20 * mm, H - 20 * mm)
    c.setLineWidth(0.6)
    c.rect(13 * mm, 13 * mm, W - 26 * mm, H - 26 * mm)

    # Watermark for duplicate copies
    if duplicate:
        c.saveState()
        c.setFillColor(colors.Color(0.7, 0.15, 0.12, alpha=0.10))
        c.setFont("Helvetica-Bold", 90)
        c.translate(W / 2, H / 2)
        c.rotate(35)
        c.drawCentredString(0, 0, "DUPLICATE")
        c.restoreState()

    # Header
    y = H - 28 * mm
    c.setFillColor(INK)
    c.setFont("Times-Bold", 22)
    c.drawCentredString(W / 2, y, school["name"].upper())
    c.setFont("Times-Roman", 10)
    y -= 6 * mm
    c.drawCentredString(W / 2, y, school.get("address", ""))
    y -= 5 * mm
    c.drawCentredString(W / 2, y, f"{school.get('affiliation', '')}   |   School Code: {school.get('school_code', '')}")
    y -= 4 * mm
    c.setLineWidth(1.2)
    c.line(20 * mm, y, W - 20 * mm, y)

    # Title
    y -= 11 * mm
    c.setFont("Times-Bold", 17)
    c.drawCentredString(W / 2, y, "TRANSFER CERTIFICATE")
    tw = c.stringWidth("TRANSFER CERTIFICATE", "Times-Bold", 17)
    c.setLineWidth(0.8)
    c.line(W / 2 - tw / 2, y - 1.6 * mm, W / 2 + tw / 2, y - 1.6 * mm)

    # TC number and date
    y -= 10 * mm
    c.setFont("Times-Bold", 10.5)
    c.drawString(20 * mm, y, f"TC No.: {record['tc_no']}")
    c.drawRightString(W - 20 * mm, y, f"Date of Issue: {fmt_date(record['issued_on'])}")
    y -= 5 * mm
    c.setFont("Times-Roman", 10)
    c.drawString(20 * mm, y, f"Admission No.: {s['admission_no']}")
    if duplicate:
        c.setFillColor(SEAL)
        c.setFont("Times-Bold", 10)
        c.drawRightString(W - 20 * mm, y, "DUPLICATE COPY")
        c.setFillColor(INK)

    # Details table
    label = ParagraphStyle("l", fontName="Times-Bold", fontSize=10.5, leading=13)
    value = ParagraphStyle("v", fontName="Times-Roman", fontSize=10.5, leading=13)
    num = ParagraphStyle("n", fontName="Times-Roman", fontSize=10.5, leading=13)

    rows = [
        ("Name of the Pupil", s["name"].upper()),
        ("Father's / Guardian's Name", s["father_name"]),
        ("Mother's Name", s.get("mother_name", "-") or "-"),
        ("Nationality", s.get("nationality", "Indian")),
        ("Religion / Category", s.get("category", "-") or "-"),
        ("Gender", s.get("gender", "-")),
        ("Date of Birth (in figures)", fmt_date(s["dob"])),
        ("Date of Birth (in words)", date_to_words(s["dob"])),
        ("Date of Admission", f"{fmt_date(s.get('admission_date'))}  (Class {s.get('class_admitted', '-')})"),
        ("Class in which last studied", record["class_last_studied"]),
        ("Qualified for promotion to", record.get("promotion_class") or "-"),
        ("School dues", record.get("fees_status", "-")),
        ("Date of leaving the school", fmt_date(record["date_of_leaving"])),
        ("Reason for leaving", record.get("reason", "-")),
        ("General conduct", record.get("conduct", "Good")),
        ("Remarks", record.get("remarks") or "-"),
    ]
    data = [[Paragraph(str(i + 1), num), Paragraph(l, label), Paragraph(str(v), value)]
            for i, (l, v) in enumerate(rows)]
    table = Table(data, colWidths=[10 * mm, 62 * mm, 98 * mm])
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa3bd")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (1, -1), colors.HexColor("#f3efe4")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    tw_, th = table.wrapOn(c, W, H)
    ty = y - 6 * mm - th
    table.drawOn(c, 20 * mm, ty)

    # Declaration
    c.setFont("Times-Italic", 10)
    c.setFillColor(INK)
    c.drawString(20 * mm, ty - 9 * mm,
                 "Certified that the above information is in accordance with the school records.")

    # Signatures
    sy = 34 * mm
    c.setLineWidth(0.7)
    for x, text in [(20 * mm, "Prepared by"), (W / 2 - 18 * mm, "Checked by"),
                    (W - 70 * mm, "Principal")]:
        c.line(x, sy, x + 50 * mm, sy)
        c.setFont("Times-Bold", 10)
        c.drawString(x, sy - 5 * mm, text)
    c.setFont("Times-Roman", 8.5)
    c.drawString(W - 70 * mm, sy - 9.5 * mm, school.get("name", ""))

    # Seal circle
    c.setStrokeColor(SEAL)
    c.setFillColor(SEAL)
    c.setLineWidth(1)
    cx, cy = W / 2 + 2 * mm, sy + 14 * mm
    c.circle(cx, cy, 12 * mm)
    c.circle(cx, cy, 10.2 * mm)
    c.setFont("Helvetica-Bold", 6.5)
    c.drawCentredString(cx, cy + 1.5 * mm, "OFFICIAL")
    c.drawCentredString(cx, cy - 2.5 * mm, "SEAL")

    c.showPage()
    c.save()
    buf.seek(0)
    return buf
