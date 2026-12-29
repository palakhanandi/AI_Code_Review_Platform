"""
Generates a downloadable PDF report for a completed review session using
reportlab (pure-Python, no external binary dependency like wkhtmltopdf).
"""
from __future__ import annotations

import os
import re
from xml.sax.saxutils import escape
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
    small = ParagraphStyle("SmallBody", parent=body, fontSize=8, leading=11, spaceAfter=5)
    report = review_session.gemini_raw_response or {}

    doc = SimpleDocTemplate(file_path, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    story = []

    story.append(Paragraph("AI Code Review &amp; Bug Prediction Report", title_style))
    story.append(Spacer(1, 12))

    meta_table = Table(
        [
            ["Repository", repo_full_name],
            ["Pull Request", f"#{pr_number} - {pr_title}"],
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
    files_analyzed = report.get("files_analyzed", [])
    if files_analyzed:
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"<b>Files included:</b> {escape(', '.join(str(name) for name in files_analyzed))}", small))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Bug Prediction (CodeBERT)", h2))
    model_note = {
        "trained": "trained fine-tuned CodeBERT model",
        "huggingface_space": "trained model hosted on Hugging Face",
        "demo_fallback": "DEMO heuristic fallback (not trained CodeBERT)",
        "unavailable": "unavailable; no prediction was produced",
        "not_applicable": "not applicable to the submitted language",
    }.get(review_session.codebert_model_source, "model source unavailable")
    prob_text = (
        f"{review_session.codebert_vulnerable_probability:.2%}"
        if review_session.codebert_vulnerable_probability is not None
        else "N/A"
    )
    story.append(
        Paragraph(
            f"Prediction: <b>{escape(review_session.codebert_predicted_label or 'N/A')}</b>; "
            f"vulnerability-class probability: <b>{prob_text}</b>; source: {escape(model_note)}. "
            "This probability is a model output, not the real-world likelihood of exploitation. "
            "A non-vulnerable prediction does not guarantee secure code.",
            body,
        )
    )
    story.append(Spacer(1, 12))

    story.append(Paragraph("AI Review Summary (Gemini)", h2))
    story.append(Paragraph(escape(review_session.gemini_summary or "No summary available."), body))
    if review_session.gemini_overall_score is not None:
        score = review_session.gemini_overall_score
        band = "Excellent" if score >= 90 else "Good" if score >= 75 else "Moderate" if score >= 60 else "Poor" if score >= 40 else "Very Poor"
        story.append(Paragraph(f"Gemini quality score: <b>{score}/100 ({band})</b>. Score bands: 90-100 Excellent, 75-89 Good, 60-74 Moderate, 40-59 Poor, 0-39 Very Poor. This is a code quality assessment, separate from vulnerability prediction, and does not guarantee secure code.", body))
    score_info = report.get("score_explanation", {})
    for label, value in (("Why this score", score_info.get("why")), ("Strengths", "; ".join(score_info.get("strengths", []))), ("Weaknesses", "; ".join(score_info.get("weaknesses", []))), ("Improvements", "; ".join(score_info.get("improvements", [])))):
        if value:
            story.append(Paragraph(f"<b>{label}:</b> {escape(str(value))}", small))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Quality Breakdown", h2))
    quality = report.get("quality_breakdown", {})
    for key in ("correctness", "readability", "maintainability", "security", "performance", "coding_practices"):
        if quality.get(key):
            story.append(Paragraph(f"<b>{escape(key.replace('_', ' ').title())}:</b> {escape(str(quality[key]))}", small))

    story.append(Paragraph("Security Analysis", h2))
    final = report.get("final_assessment", {})
    insecure_jwt_default = any(
        re.search(r"\b(?:JWT_SECRET|SECRET_KEY)\b", str(item.get("evidence", "")), re.I)
        and re.search(r"CHANGE_ME|INSECURE|development|default|secret", str(item.get("evidence", "")), re.I)
        for item in report.get("issues", [])
    )
    story.append(Paragraph(escape(str(final.get("security_observations") or "Security findings are limited to evidence in the submitted review scope.")), body))
    security_issues = [issue for issue in issues if str(issue.category).lower() == "security"]
    story.append(Paragraph(f"Evidence-backed security findings: {len(security_issues)}. No findings does not prove the code is secure.", small))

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
        story.append(Spacer(1, 12))
        story.append(Paragraph("Detailed Issue Explanations", h2))
        details = report.get("issues", [])
        for issue in issues:
            detail = next((item for item in details if item.get("title") == issue.title and item.get("file") == issue.file_path), {})
            story.append(Paragraph(escape(issue.title), styles["Heading3"]))
            story.append(Paragraph(f"<b>{escape(issue.severity)} · {escape(issue.category)} · {escape(issue.file_path or 'File not specified')}" + (f":{issue.line_number}" if issue.line_number else "") + "</b>", small))
            for label, value in (("What was detected", issue.description), ("Exact source evidence", detail.get("evidence")), ("Technical explanation", detail.get("technical_explanation")), ("Beginner explanation", detail.get("beginner_explanation")), ("Potential impact", detail.get("impact")), ("Recommended fix", issue.suggestion), ("Priority", detail.get("priority")), ("Verify the fix", detail.get("verification"))):
                if value:
                    story.append(Paragraph(f"<b>{label}:</b> {escape(str(value))}", small))
            if detail.get("corrected_code"):
                story.append(Paragraph(f"<b>Example:</b><br/><font name='Courier'>{escape(str(detail['corrected_code']))}</font>", small))

    story.append(Paragraph("AI Recommendations", h2))
    for recommendation in report.get("recommendations", []):
        story.append(Paragraph(f"• {escape(str(recommendation))}", small))
    story.append(Paragraph("Final Assessment", h2))
    production_readiness = (
        "Not production-ready: submitted source contains an insecure JWT secret default. Replace it and verify production startup rejects insecure values."
        if insecure_jwt_default
        else final.get("production_readiness")
    )
    for label, value in (("Overall quality", final.get("overall_quality")), ("Key issues", "; ".join(final.get("key_issues", []))), ("Security observations", final.get("security_observations")), ("Production readiness", production_readiness), ("First action", final.get("first_action")), ("Next steps", "; ".join(final.get("next_steps", [])))):
        if value:
            story.append(Paragraph(f"<b>{label}:</b> {escape(str(value))}", small))
    if review_session.files_analyzed <= 1:
        story.append(Paragraph("Only one file was analyzed; production readiness of the entire application cannot be guaranteed.", small))
    story.append(Paragraph("Deployment checks: validate authentication and authorization, secret handling, production configuration, dependency updates, automated test coverage, and runtime monitoring against the complete application.", small))

    doc.build(story)
    return file_path
