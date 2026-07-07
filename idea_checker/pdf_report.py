from __future__ import annotations

from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def render_report_pdf(
    output_path: Path,
    report_content: dict[str, Any],
    idea_id: int,
    name: str,
    overall_score: int,
) -> None:
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("ReportTitle", parent=styles["Title"], spaceAfter=4)
    meta_style = ParagraphStyle(
        "Meta", parent=styles["Normal"], textColor="#555555", spaceAfter=18
    )
    heading_style = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"], spaceBefore=16, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "SectionBody", parent=styles["BodyText"], spaceAfter=6, leading=15
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=LETTER,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
    )

    story = [
        Paragraph(report_content["title"], title_style),
        Paragraph(
            f"Idea #{idea_id} — {name} — Overall score: {overall_score}/10", meta_style
        ),
    ]
    for section in report_content["sections"]:
        story.append(Paragraph(section["heading"], heading_style))
        for para in section["body"].split("\n\n"):
            story.append(Paragraph(para.replace("\n", "<br/>"), body_style))
        story.append(Spacer(1, 4))

    doc.build(story)
