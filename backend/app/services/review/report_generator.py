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
