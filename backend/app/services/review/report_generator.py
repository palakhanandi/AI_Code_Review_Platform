"""
Generates a downloadable PDF report for a completed review session using
reportlab (pure-Python, no external binary dependency like wkhtmltopdf).
"""
from __future__ import annotations

import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "generated_reports")


def _ensure_reports_dir() -> str:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    return REPORTS_DIR


def generate_review_pdf(review_session, issues: list, repo_full_name: str, pr_title: str, pr_number: int) -> str:
    """Builds a PDF summarizing the review session and returns its file path."""
    reports_dir = _ensure_reports_dir()
    filename = f"review_{review_session.id}_{int(datetime.utcnow().timestamp())}.pdf"
    file_path = os.path.join(reports_dir, filename)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], fontSize=18)
    h2 = styles["Heading2"]
    body = styles["BodyText"]

    doc = SimpleDocTemplate(file_path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    story = []

    story.append(Paragraph("AI Code Review &amp; Bug Prediction Report", title_style))
    story.append(Spacer(1, 12))

    meta_table = Table(
        [
            ["Repository", repo_full_name],
            ["Pull Request", f"#{pr_number} — {pr_title}"],
            ["Generated", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")],
            ["Files Analyzed", str(review_session.files_analyzed)],
            ["Lines Changed", str(review_session.lines_changed)],
        ],
        colWidths=[4 * cm, 11 * cm],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 16))

    story.append(Paragraph("Bug Prediction (CodeBERT)", h2))
    model_note = (
        "fine-tuned model" if review_session.codebert_model_source == "trained"
        else "DEMO heuristic fallback — no trained weights were loaded"
    )
    prob_text = (
        f"{review_session.codebert_vulnerable_probability:.2%}"
        if review_session.codebert_vulnerable_probability is not None
        else "N/A"
    )
    story.append(
        Paragraph(
            f"Predicted label: <b>{review_session.codebert_predicted_label or 'N/A'}</b> "
            f"&nbsp;|&nbsp; Probability: <b>{prob_text}</b> &nbsp;|&nbsp; Source: {model_note}",
            body,
        )
    )
    story.append(Spacer(1, 12))

    story.append(Paragraph("AI Review Summary (Gemini)", h2))
    story.append(Paragraph(review_session.gemini_summary or "No summary available.", body))
    if review_session.gemini_overall_score is not None:
        story.append(Paragraph(f"Overall score: <b>{review_session.gemini_overall_score}/100</b>", body))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Detected Issues", h2))
    if not issues:
        story.append(Paragraph("No issues were detected.", body))
    else:
        rows = [["Severity", "Category", "Source", "File", "Title"]]
        for issue in issues:
            rows.append(
                [
                    issue.severity,
                    issue.category,
                    issue.source,
                    issue.file_path or "-",
                    issue.title,
                ]
            )
        issue_table = Table(rows, colWidths=[2 * cm, 2.5 * cm, 2 * cm, 4 * cm, 4.5 * cm], repeatRows=1)
        issue_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(issue_table)

    doc.build(story)
    return file_path
