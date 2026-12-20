"""
Gemini-based contextual code review service.

Responsibility: given PR metadata + diff/source context, ask Gemini for a
structured JSON review (summary, issues, score, recommendations), validate
the shape of what comes back, and return a clean Python dict. Never
fabricates a result if the API call fails — callers must handle
GeminiAPIError / GeminiInvalidResponseError explicitly.
"""
from __future__ import annotations

import json
import re
from typing import Any

import google.generativeai as genai

from app.config import get_settings
from app.utils.errors import GeminiAPIError, GeminiInvalidResponseError

settings = get_settings()

ALLOWED_CATEGORIES = {"Bug", "Security", "Performance", "Code Quality", "Maintainability", "Style"}
ALLOWED_SEVERITIES = {"Critical", "High", "Medium", "Low", "Info"}


SYSTEM_INSTRUCTIONS = """You are a senior software engineer and security-focused
code reviewer performing a detailed pull-request review.

Analyze every changed file carefully for:

1. BUGS:
   - Logical errors, incorrect conditions, edge cases and runtime errors.
   - Incorrect API usage and exception handling.

2. SECURITY:
   - Hardcoded secrets, insecure defaults and exposed credentials.
   - Authentication, authorization and input-validation weaknesses.
   - Injection vulnerabilities and unsafe operations.

3. CODE QUALITY:
   - Missing module, class and function docstrings where appropriate.
   - Incorrect or inconsistent indentation and formatting.
   - Unnecessary complexity, duplicated code and poor naming.
   - Violations of language-specific best practices.

4. MAINTAINABILITY:
   - Fragile file paths and assumptions about project structure.
   - Poor separation of responsibilities.
   - Missing type hints where beneficial.
   - Difficult-to-maintain implementations.

5. PERFORMANCE:
   - Inefficient algorithms and unnecessary repeated operations.
   - Unnecessary memory or resource usage.
   - Incorrect caching configuration and optimization opportunities.

6. PYTHON-SPECIFIC CHECKS:
   - Module docstrings should appear before imports.
   - Check pathlib usage and portability.
   - Check decorators and cache configuration.
   - Check PEP 8 formatting and Python conventions.
   - Check appropriate type hints and documentation.

7. IMPROVEMENTS:
   - Suggest concrete, actionable improvements.
   - Distinguish actual defects from optional style preferences.
   - Never report a preference as a confirmed bug.

IMPORTANT:
- Review the complete available diff and source context.
- Do not invent issues, line numbers or vulnerabilities.
- Do not flag unchanged code unless it is directly relevant.
- Do not recommend unnecessary changes to already-correct code.
- Prioritize security and correctness over cosmetic suggestions.
- Avoid duplicate findings.
- Only report actionable findings supported by the code.

Respond with STRICT JSON ONLY (no markdown fences, no commentary)
matching exactly this shape:

{
  "summary": "<2-4 sentence overall summary>",
  "issues": [
    {
      "title": "<short title>",
      "category": "Bug|Security|Performance|Code Quality|Maintainability|Style",
      "severity": "Critical|High|Medium|Low|Info",
      "file": "<file path, or null>",
      "line": <line number as integer, or null>,
      "description": "<what the issue is>",
      "suggestion": "<concrete suggested fix>"
    }
  ],
  "overall_score": <integer 0-100, higher is better code quality>,
  "recommendations": ["<general recommendation>", "..."]
}

Only report issues that can be justified from the provided code.
If no actionable issues are found, return an empty issues array."""

def _build_prompt(pr_title: str, pr_description: str, files: list[dict]) -> str:
    parts = [
        f"Pull Request Title: {pr_title}",
        f"Pull Request Description: {pr_description or '(none provided)'}",
        "",
        "Changed files and diffs:",
    ]
    for f in files:
        patch = f.get("patch") or "(no textual diff available - binary or too large)"
        parts.append(f"\n--- FILE: {f['filename']} ({f['status']}) ---\n{patch}")
    return "\n".join(parts)


def _extract_json(raw_text: str) -> dict[str, Any]:
    """Gemini is instructed to return raw JSON, but models sometimes wrap
    it in markdown fences anyway — strip those defensively before parsing."""
    text = raw_text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise GeminiInvalidResponseError(f"Gemini response was not valid JSON: {exc}") from exc


def _validate_and_normalize(data: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise GeminiInvalidResponseError("Gemini response was not a JSON object.")

    summary = data.get("summary")
    if not isinstance(summary, str):
        raise GeminiInvalidResponseError("Gemini response is missing a valid 'summary'.")

    raw_issues = data.get("issues", [])
    if not isinstance(raw_issues, list):
        raise GeminiInvalidResponseError("Gemini response 'issues' must be a list.")

    issues = []
    for item in raw_issues:
        if not isinstance(item, dict):
            continue
        category = item.get("category") if item.get("category") in ALLOWED_CATEGORIES else "Code Quality"
        severity = item.get("severity") if item.get("severity") in ALLOWED_SEVERITIES else "Info"
        issues.append(
            {
                "title": str(item.get("title", "Untitled issue"))[:512],
                "category": category,
                "severity": severity,
                "file": item.get("file"),
                "line": item.get("line") if isinstance(item.get("line"), int) else None,
                "description": str(item.get("description", ""))[:4000],
                "suggestion": str(item.get("suggestion", ""))[:4000],
            }
        )

    score = data.get("overall_score")
    if not isinstance(score, (int, float)):
        score = None
    else:
        score = max(0, min(100, int(score)))

    recommendations = data.get("recommendations", [])
    if not isinstance(recommendations, list):
        recommendations = []

    return {
        "summary": summary,
        "issues": issues,
        "overall_score": score,
        "recommendations": [str(r) for r in recommendations][:20],
    }


def run_gemini_review(pr_title: str, pr_description: str, files: list[dict]) -> dict[str, Any]:
    """Calls Gemini and returns a validated review dict. Raises
    GeminiAPIError if the API call itself fails, or
    GeminiInvalidResponseError if the response can't be validated."""
    if not settings.GEMINI_API_KEY:
        raise GeminiAPIError(
            "Gemini API key is not configured on the server. Set GEMINI_API_KEY in the backend .env file."
        )

    genai.configure(api_key=settings.GEMINI_API_KEY)
    model = genai.GenerativeModel(settings.GEMINI_MODEL, system_instruction=SYSTEM_INSTRUCTIONS)

    prompt = _build_prompt(pr_title, pr_description, files)

    try:
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.2,
                response_mime_type="application/json",
            ),
        )
    except Exception as exc:  # google-generativeai raises several exception types
        raise GeminiAPIError(f"Gemini API call failed: {exc}") from exc

    if not getattr(response, "text", None):
        raise GeminiInvalidResponseError("Gemini returned an empty response.")

    data = _extract_json(response.text)
    return _validate_and_normalize(data)
