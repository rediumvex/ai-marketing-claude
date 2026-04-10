#!/usr/bin/env python3
"""
generate_pdf_report.py — Client-ready PDF marketing report via reportlab

Consumes the JSON data structure described in skills/market-report/SKILL.md
and produces a branded multi-page PDF with score gauges, bar charts,
findings tables, and action plans.

Usage:
    python3 generate_pdf_report.py <data.json> [output.pdf]
    python3 generate_pdf_report.py            # demo mode with sample data

Requires:
    pip3 install reportlab
"""

import sys
import json
import math
from datetime import date

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak, Image, Flowable,
    )
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.pdfgen import canvas
except ImportError:
    print("ERROR: reportlab not installed. Run: pip3 install reportlab", file=sys.stderr)
    sys.exit(1)


# Professional palette
PALETTE = {
    "primary": colors.HexColor("#1B2A4A"),
    "accent": colors.HexColor("#2D5BFF"),
    "highlight": colors.HexColor("#FF6B35"),
    "success": colors.HexColor("#00C853"),
    "warning": colors.HexColor("#FFB300"),
    "danger": colors.HexColor("#FF1744"),
    "bg_light": colors.HexColor("#F5F7FA"),
    "text": colors.HexColor("#2C3E50"),
    "muted": colors.HexColor("#7F8C9B"),
    "border": colors.HexColor("#E0E6ED"),
}

SEVERITY_COLORS = {
    "Critical": PALETTE["danger"],
    "High": PALETTE["highlight"],
    "Medium": PALETTE["warning"],
    "Low": PALETTE["accent"],
}


def score_color(score):
    if score >= 80:
        return PALETTE["success"]
    if score >= 60:
        return PALETTE["accent"]
    if score >= 40:
        return PALETTE["warning"]
    return PALETTE["danger"]


def score_grade(score):
    if score >= 90: return "A"
    if score >= 80: return "B"
    if score >= 70: return "C"
    if score >= 60: return "D"
    return "F"


class ScoreGauge(Flowable):
    """Circular score gauge."""

    def __init__(self, score, size=2.2 * inch):
        Flowable.__init__(self)
        self.score = max(0, min(100, score))
        self.size = size
        self.width = size
        self.height = size

    def draw(self):
        c = self.canv
        cx, cy = self.size / 2, self.size / 2
        r = self.size / 2 - 10

        # Background ring
        c.setStrokeColor(PALETTE["border"])
        c.setLineWidth(12)
        c.circle(cx, cy, r, stroke=1, fill=0)

        # Score arc
        c.setStrokeColor(score_color(self.score))
        c.setLineWidth(12)
        c.setLineCap(1)
        extent = -360 * (self.score / 100)
        c.arc(cx - r, cy - r, cx + r, cy + r, 90, extent)

        # Center score text
        c.setFillColor(PALETTE["primary"])
        c.setFont("Helvetica-Bold", 38)
        c.drawCentredString(cx, cy - 8, str(int(self.score)))
        c.setFont("Helvetica", 10)
        c.setFillColor(PALETTE["muted"])
        c.drawCentredString(cx, cy - 26, "/ 100")

        # Grade
        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(score_color(self.score))
        c.drawCentredString(cx, cy + 18, score_grade(self.score))


class ScoreBar(Flowable):
    """Horizontal bar chart of category scores."""

    def __init__(self, categories, width=6 * inch, row_h=0.35 * inch):
        Flowable.__init__(self)
        self.categories = categories
        self.width = width
        self.row_h = row_h
        self.height = row_h * len(categories) + 10

    def draw(self):
        c = self.canv
        label_w = 2.2 * inch
        bar_w = self.width - label_w - 0.6 * inch
        y = self.height - self.row_h

        for name, data in self.categories.items():
            score = data.get("score", 0)
            c.setFillColor(PALETTE["text"])
            c.setFont("Helvetica", 9)
            c.drawString(0, y + 8, name)

            c.setFillColor(PALETTE["bg_light"])
            c.rect(label_w, y + 5, bar_w, 14, fill=1, stroke=0)

            fill_w = bar_w * (score / 100)
            c.setFillColor(score_color(score))
            c.rect(label_w, y + 5, fill_w, 14, fill=1, stroke=0)

            c.setFillColor(PALETTE["text"])
            c.setFont("Helvetica-Bold", 9)
            c.drawString(label_w + bar_w + 6, y + 8, f"{int(score)}")

            y -= self.row_h


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "H1", parent=styles["Heading1"],
        fontName="Helvetica-Bold", fontSize=24, textColor=PALETTE["primary"],
        spaceAfter=12, leading=28,
    ))
    styles.add(ParagraphStyle(
        "H2", parent=styles["Heading2"],
        fontName="Helvetica-Bold", fontSize=16, textColor=PALETTE["primary"],
        spaceBefore=16, spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "Body", parent=styles["BodyText"],
        fontName="Helvetica", fontSize=10, textColor=PALETTE["text"],
        leading=14, spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        "Muted", parent=styles["BodyText"],
        fontName="Helvetica", fontSize=9, textColor=PALETTE["muted"],
        leading=12,
    ))
    styles.add(ParagraphStyle(
        "Centered", parent=styles["BodyText"],
        fontName="Helvetica", fontSize=11, alignment=TA_CENTER,
        textColor=PALETTE["text"], leading=15,
    ))
    return styles


def build_cover(story, styles, data):
    story.append(Spacer(1, 0.6 * inch))
    story.append(Paragraph("Marketing Audit Report", styles["H1"]))
    story.append(Paragraph(
        f'<font color="#7F8C9B">{data.get("url", "")}</font>', styles["Centered"]))
    story.append(Paragraph(
        f'<font color="#7F8C9B">{data.get("date", date.today().isoformat())}</font>',
        styles["Centered"]))
    story.append(Spacer(1, 0.5 * inch))

    gauge = ScoreGauge(data.get("overall_score", 0))
    t = Table([[gauge]], colWidths=[6 * inch])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(t)
    story.append(Spacer(1, 0.3 * inch))

    summary = data.get("executive_summary", "")
    if summary:
        story.append(Paragraph("<b>Executive Summary</b>", styles["H2"]))
        story.append(Paragraph(summary, styles["Body"]))
    story.append(PageBreak())


def build_scores_page(story, styles, data):
    story.append(Paragraph("Score Breakdown", styles["H1"]))
    story.append(Spacer(1, 0.2 * inch))

    cats = data.get("categories", {})
    story.append(ScoreBar(cats))
    story.append(Spacer(1, 0.3 * inch))

    rows = [["Category", "Score", "Weight", "Status"]]
    for name, info in cats.items():
        score = info.get("score", 0)
        status = ("Strong" if score >= 80 else
                  "Solid" if score >= 60 else
                  "Needs work" if score >= 40 else "Critical")
        rows.append([name, f"{int(score)}/100", info.get("weight", ""), status])

    t = Table(rows, colWidths=[2.5 * inch, 1 * inch, 1 * inch, 1.5 * inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALETTE["primary"]),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALETTE["bg_light"]]),
        ("GRID", (0, 0), (-1, -1), 0.5, PALETTE["border"]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t)
    story.append(PageBreak())


def build_findings_page(story, styles, data):
    story.append(Paragraph("Key Findings", styles["H1"]))
    story.append(Spacer(1, 0.15 * inch))

    findings = data.get("findings", [])
    if not findings:
        story.append(Paragraph("No findings recorded.", styles["Muted"]))
        story.append(PageBreak())
        return

    for f in findings:
        sev = f.get("severity", "Medium")
        title = f.get("title") or f.get("finding", "")
        body = f.get("finding") if "title" in f else ""
        col = SEVERITY_COLORS.get(sev, PALETTE["muted"])

        label = Paragraph(f'<font color="{col.hexval()}"><b>[{sev}]</b></font> <b>{title}</b>',
                          styles["Body"])
        story.append(label)
        if body:
            story.append(Paragraph(body, styles["Body"]))
        if f.get("evidence"):
            story.append(Paragraph(f'<i>Evidence:</i> {f["evidence"]}', styles["Muted"]))
        if f.get("fix"):
            story.append(Paragraph(f'<b>Fix:</b> {f["fix"]}', styles["Body"]))
        story.append(Spacer(1, 0.1 * inch))

    story.append(PageBreak())


def build_action_plan(story, styles, data):
    story.append(Paragraph("Prioritized Action Plan", styles["H1"]))

    sections = [
        ("This Week — Quick Wins", "quick_wins"),
        ("This Month — High-Leverage", "medium_term"),
        ("This Quarter — Strategic", "strategic"),
    ]
    for title, key in sections:
        items = data.get(key, [])
        if not items:
            continue
        story.append(Paragraph(title, styles["H2"]))
        for i, item in enumerate(items, 1):
            story.append(Paragraph(f"{i}. {item}", styles["Body"]))
        story.append(Spacer(1, 0.1 * inch))
    story.append(PageBreak())


def build_competitors(story, styles, data):
    comps = data.get("competitors", [])
    if not comps:
        return
    story.append(Paragraph("Competitive Landscape", styles["H1"]))
    story.append(Spacer(1, 0.15 * inch))

    brand = data.get("brand_name", "You")
    header = ["", brand] + [c.get("name", f"Comp {i+1}") for i, c in enumerate(comps[:3])]
    rows = [header]
    for field, label in [
        ("positioning", "Positioning"),
        ("pricing", "Pricing"),
        ("social_proof", "Social Proof"),
        ("content", "Content"),
    ]:
        row = [label, data.get(field, "—")]
        for c in comps[:3]:
            row.append(c.get(field, "—"))
        rows.append(row)

    t = Table(rows, colWidths=[1.1 * inch] + [1.4 * inch] * (len(header) - 1))
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PALETTE["primary"]),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, PALETTE["border"]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(PageBreak())


def build_methodology(story, styles):
    story.append(Paragraph("Methodology", styles["H1"]))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(
        "Scores are the weighted average of six dimensions: Content & Messaging "
        "(25%), Conversion Optimization (20%), SEO & Discoverability (20%), "
        "Competitive Positioning (15%), Brand & Trust (10%), and Growth & Strategy "
        "(10%). Each dimension is scored 0–100 by a specialist subagent using "
        "automated extraction (analyze_page.py) plus qualitative review of the "
        "actual page content. Findings are ranked by estimated revenue impact.",
        styles["Body"],
    ))
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph(
        '<font color="#7F8C9B">Generated with the AI Marketing toolkit for Claude Code.</font>',
        styles["Muted"],
    ))


def generate_report(data, output_path):
    doc = SimpleDocTemplate(
        output_path, pagesize=letter,
        leftMargin=0.8 * inch, rightMargin=0.8 * inch,
        topMargin=0.8 * inch, bottomMargin=0.8 * inch,
        title=f"Marketing Audit — {data.get('brand_name', '')}",
        author="AI Marketing toolkit",
    )
    styles = make_styles()
    story = []

    build_cover(story, styles, data)
    build_scores_page(story, styles, data)
    build_findings_page(story, styles, data)
    build_action_plan(story, styles, data)
    build_competitors(story, styles, data)
    build_methodology(story, styles)

    doc.build(story)
    return output_path


def sample_data():
    return {
        "url": "https://example.com",
        "brand_name": "Example",
        "date": date.today().isoformat(),
        "overall_score": 62,
        "executive_summary": (
            "Example is a mid-performing SaaS site with strong SEO fundamentals "
            "but a weak value proposition and thin social proof. Fixing the "
            "homepage headline and adding 3 named testimonials could lift "
            "signup conversion 20–35%."
        ),
        "categories": {
            "Content & Messaging": {"score": 58, "weight": "25%"},
            "Conversion Optimization": {"score": 52, "weight": "20%"},
            "SEO & Discoverability": {"score": 78, "weight": "20%"},
            "Competitive Positioning": {"score": 60, "weight": "15%"},
            "Brand & Trust": {"score": 70, "weight": "10%"},
            "Growth & Strategy": {"score": 55, "weight": "10%"},
        },
        "findings": [
            {"severity": "Critical", "title": "Generic hero headline",
             "evidence": "H1: 'Welcome to Example — The Platform for Modern Teams'",
             "fix": "Rewrite to outcome + audience: 'Cut reporting time 75%.'"},
            {"severity": "High", "title": "No named testimonials",
             "evidence": "Only 'Happy Customer' attribution on homepage",
             "fix": "Capture 3 testimonials with name, role, photo, and outcome."},
        ],
        "quick_wins": [
            "Rewrite homepage H1 with specific outcome + audience",
            "Add 3 named testimonials with photos to homepage",
            "Shorten signup form from 7 fields to 3",
        ],
        "medium_term": [
            "Publish 6 target-keyword blog posts",
            "Build comparison pages vs top 2 competitors",
        ],
        "strategic": [
            "Launch referral program",
            "Build category authority with original research",
        ],
    }


def main():
    if len(sys.argv) < 2:
        data = sample_data()
        out = "MARKETING-REPORT-sample.pdf"
    else:
        with open(sys.argv[1]) as f:
            data = json.load(f)
        out = sys.argv[2] if len(sys.argv) > 2 else "MARKETING-REPORT.pdf"

    path = generate_report(data, out)
    print(f"Generated: {path}")


if __name__ == "__main__":
    main()
