
"""
Gemini-based contextual code review service.

Generates detailed, human-readable code review reports with:
- Overall quality score and explanation.
- Code quality breakdown.
- Detailed issue descriptions and impacts.
- Practical fixes and priorities.
- Developer-friendly and beginner-friendly explanations.
- Final assessment and recommendations.
"""

from __future__ import annotations

import json
import re
from typing import Any

import google.generativeai as genai

from app.config import get_settings
from app.utils.errors import GeminiAPIError, GeminiInvalidResponseError


settings = get_settings()

ALLOWED_CATEGORIES = {
    "Bug",
    "Security",
    "Performance",
    "Code Quality",
    "Maintainability",
    "Style",
}

ALLOWED_SEVERITIES = {
    "Critical",
    "High",
    "Medium",
    "Low",
    "Info",
}

SYSTEM_INSTRUCTIONS = """
You are an expert senior software engineer, application security
analyst, and professional code reviewer.

Your responsibility is to analyze submitted source code and generate
a detailed, accurate, and easy-to-understand code review report.

Your report must be understandable to:
1. Experienced software developers.
2. Beginner programmers.
3. Users with limited technical knowledge.

Analyze the submitted code across these dimensions:

1. BUG DETECTION
- Logical errors.
- Incorrect conditions.
- Runtime errors.
- Unhandled exceptions.
- Edge cases.
- Incorrect API usage.
- Invalid input handling.

2. SECURITY ANALYSIS
- Hardcoded passwords and secrets.
- Insecure JWT configuration.
- Authentication and authorization problems.
- SQL injection and other injection vulnerabilities.
- Unsafe file operations.
- Path traversal.
- Improper input validation.
- Sensitive information exposure.
- Insecure configuration defaults.

3. CODE QUALITY
- Readability.
- Naming conventions.
- Missing documentation where appropriate.
- Incorrect indentation.
- Unnecessary imports.
- Duplicate code.
- Poor code organization.
- Language-specific best practices.

4. PERFORMANCE
- Inefficient algorithms.
- Unnecessary loops.
- Repeated computations.
- Unnecessary database operations.
- Memory inefficiencies.
- Incorrect caching configurations.

5. MAINTAINABILITY
- Fragile file paths.
- Hardcoded assumptions.
- Poor modularity.
- Unnecessary complexity.
- Difficult-to-maintain implementations.
- Missing type hints where beneficial.

IMPORTANT REVIEW RULES:

- Analyze the actual submitted code.
- Never invent vulnerabilities or defects.
- Never fabricate line numbers.
- Do not flag correct code as incorrect.
- Do not report unchanged code unless relevant.
- Avoid duplicate findings.
- Distinguish actual problems from optional improvements.
- Explain why every detected issue matters.
- Give technically correct solutions.
- Do not claim that code is completely secure.
- Do not invent individual quality measurements.
- Do not generate arbitrary scores.
- Recommendations must be relevant to the submitted code.

GEMINI QUALITY SCORE:

Generate an overall quality score between 0 and 100.

The score represents your assessment of overall code quality,
readability, maintainability, structure, reliability and
coding practices.

It is NOT a security guarantee.

Score interpretation:

90-100: Excellent
75-89: Good
60-74: Moderate
40-59: Poor
0-39: Very Poor

Explain:
- What the score indicates.
- Why the code received this score.
- What aspects are good.
- What problems reduce the score.
- What improvements would increase the score.

Do not award a high score automatically.

QUALITY BREAKDOWN:

Provide descriptive explanations for:
- Readability.
- Maintainability.
- Security.
- Performance.
- Coding practices.

Only assess what can reasonably be evaluated from the submitted code.
Do not invent separate numerical scores for these dimensions.

ISSUE EXPLANATIONS:

For every detected issue, explain:

1. What was detected?
2. Why does it matter?
3. What could happen if it is not fixed?
4. How should the developer fix it?
5. What is its priority?

Use simple, understandable English alongside technical explanations.

SEVERITY:

Critical: Severe security or functional problems.
High: Significant security or functional problems.
Medium: Meaningful reliability, maintainability or performance issues.
Low: Minor improvements.
Info: Optional suggestions.

FINAL ASSESSMENT:

Provide an overall conclusion explaining:
- The current condition of the code.
- Its important strengths.
- Its most important weaknesses.
- Whether it is suitable for production.
- What should be fixed first.

Do not claim production readiness if serious issues remain.

IMPORTANT CODEBERT RULE:

You are responsible for Gemini code review findings.
Do not invent CodeBERT predictions or vulnerability probabilities.
CodeBERT results are generated separately by the application's ML model.

OUTPUT FORMAT:

Return STRICT JSON ONLY.

Use exactly this structure:

{
  "summary": "Overall review summary.",
  "overall_score": 0,
  "score_explanation": "Detailed explanation of the score.",
  "score_strengths": [
    "Identified strengths."
  ],
  "score_improvement_areas": [
    "Areas requiring improvement."
  ],
  "quality_breakdown": {
    "readability": "Detailed explanation.",
    "maintainability": "Detailed explanation.",
    "security": "Detailed explanation.",
    "performance": "Detailed explanation.",
    "coding_practices": "Detailed explanation."
  },
  "issues": [
    {
      "title": "Issue title.",
      "category": "Bug|Security|Performance|Code Quality|Maintainability|Style",
      "severity": "Critical|High|Medium|Low|Info",
      "file": "File path or null.",
      "line": null,
      "description": "Technical explanation.",
      "simple_explanation": "Explanation understandable to beginners.",
      "why_it_matters": "Why this issue matters.",
      "potential_impact": "Possible consequences if not fixed.",
      "suggestion": "Specific technical solution.",
      "priority": "Fix immediately|Fix before production|Recommended|Optional"
    }
  ],
  "recommendations": [
    "Specific actionable recommendation."
  ],
  "final_assessment": "Detailed overall conclusion.",
  "production_readiness": {
    "status": "Ready|Needs Improvement|Not Ready|Cannot Determine",
    "explanation": "Explain the assessment."
  }
}

FINAL VALIDATION:

- Return valid JSON only.
- Ensure all required fields are present.
- Use only allowed category and severity values.
- Use accurate line numbers or null.
- Do not duplicate issues.
- Make every explanation meaningful.
- Do not provide generic filler.
- Never confuse a quality score with security confidence.
- Do not claim that a model prediction proves security.
"""


def _build_prompt(
    pr_title: str,
    pr_description: str,
    files: list[dict],
) -> str:

    parts = [
        f"Pull Request Title: {pr_title}",
        f"Pull Request Description: {pr_description or '(none provided)'}",
        "",
        "Review the following submitted source files.",
        "Explain all findings in understandable language.",
        "",
    ]

    for file_data in files:
        filename = file_data.get("filename", "unknown")
        status = file_data.get("status", "uploaded")
        patch = file_data.get("patch") or file_data.get("content")

        if not patch:
            patch = "(No textual source or diff available.)"

        parts.append(
            f"\n--- FILE: {filename} ({status}) ---\n{patch}"
        )

    return "\n".join(parts)


def _extract_json(raw_text: str) -> dict[str, Any]:
    """Extract and parse Gemini's JSON response."""

    text = raw_text.strip()

    text = re.sub(
        r"^```(?:json)?\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(r"\s*```$", "", text)

    try:
        result = json.loads(text)

    except json.JSONDecodeError as exc:
        raise GeminiInvalidResponseError(
            f"Gemini response was not valid JSON: {exc}"
        ) from exc

    if not isinstance(result, dict):
        raise GeminiInvalidResponseError(
            "Gemini response must be a JSON object."
        )

    return result


def _safe_text(value: Any, default: str = "") -> str:
    """Convert response values into safe text."""

    if isinstance(value, str):
        return value[:4000]

    if value is None:
        return default

    return str(value)[:4000]


def _validate_and_normalize(
    data: dict[str, Any],
) -> dict[str, Any]:
    """Validate and normalize the expanded Gemini report."""

    if not isinstance(data, dict):
        raise GeminiInvalidResponseError(
            "Gemini response was not a JSON object."
        )

    summary = data.get("summary")

    if not isinstance(summary, str):
        raise GeminiInvalidResponseError(
            "Gemini response is missing a valid summary."
        )

    raw_issues = data.get("issues", [])

    if not isinstance(raw_issues, list):
        raise GeminiInvalidResponseError(
            "Gemini issues must be a list."
        )

    issues = []

    for item in raw_issues:

        if not isinstance(item, dict):
            continue

        category = item.get("category")

        if category not in ALLOWED_CATEGORIES:
            category = "Code Quality"

        severity = item.get("severity")

        if severity not in ALLOWED_SEVERITIES:
            severity = "Info"

        line = item.get("line")

        if (
            isinstance(line, bool)
            or not isinstance(line, int)
            or line < 1
        ):
            line = None

        priority = _safe_text(
            item.get("priority"),
            "Recommended",
        )

        allowed_priorities = {
            "Fix immediately",
            "Fix before production",
            "Recommended",
            "Optional",
        }

        if priority not in allowed_priorities:
            priority = "Recommended"

        issues.append(
            {
                "title": _safe_text(
                    item.get("title"),
                    "Untitled issue",
                )[:512],

                "category": category,

                "severity": severity,

                "file": (
                    item.get("file")
                    if isinstance(item.get("file"), str)
                    else None
                ),

                "line": line,

                "description": _safe_text(
                    item.get("description")
                ),

                "simple_explanation": _safe_text(
                    item.get("simple_explanation")
                ),

                "why_it_matters": _safe_text(
                    item.get("why_it_matters")
                ),

                "potential_impact": _safe_text(
                    item.get("potential_impact")
                ),

                "suggestion": _safe_text(
                    item.get("suggestion")
                ),

                "priority": priority,
            }
        )

    score = data.get("overall_score")

    if (
        isinstance(score, bool)
        or not isinstance(score, (int, float))
    ):
        score = None

    else:
        score = max(0, min(100, int(score)))

    quality = data.get("quality_breakdown")

    if not isinstance(quality, dict):
        quality = {}

    quality_breakdown = {
        "readability": _safe_text(
            quality.get("readability")
        ),
        "maintainability": _safe_text(
            quality.get("maintainability")
        ),
        "security": _safe_text(
            quality.get("security")
        ),
        "performance": _safe_text(
            quality.get("performance")
        ),
        "coding_practices": _safe_text(
            quality.get("coding_practices")
        ),
    }

    strengths = data.get("score_strengths", [])

    if not isinstance(strengths, list):
        strengths = []

    improvement_areas = data.get(
        "score_improvement_areas", []
    )

    if not isinstance(improvement_areas, list):
        improvement_areas = []

    recommendations = data.get("recommendations", [])

    if not isinstance(recommendations, list):
        recommendations = []

    readiness = data.get("production_readiness")

    if not isinstance(readiness, dict):
        readiness = {}

    readiness_status = readiness.get("status")

    allowed_statuses = {
        "Ready",
        "Needs Improvement",
        "Not Ready",
        "Cannot Determine",
    }

    if readiness_status not in allowed_statuses:
        readiness_status = "Cannot Determine"

    return {
        # Existing response fields
        "summary": summary,
        "issues": issues,
        "overall_score": score,
        "recommendations": [
            _safe_text(r) for r in recommendations[:20]
        ],

        # New detailed reporting fields
        "score_explanation": _safe_text(
            data.get("score_explanation")
        ),

        "score_strengths": [
            _safe_text(x) for x in strengths[:15]
        ],

        "score_improvement_areas": [
            _safe_text(x) for x in improvement_areas[:15]
        ],

        "quality_breakdown": quality_breakdown,

        "final_assessment": _safe_text(
            data.get("final_assessment")
        ),

        "production_readiness": {
            "status": readiness_status,
            "explanation": _safe_text(
                readiness.get("explanation")
            ),
        },
    }


def run_gemini_review(
    pr_title: str,
    pr_description: str,
    files: list[dict],
) -> dict[str, Any]:
    """
    Execute Gemini review and return a detailed validated report.

    Raises GeminiAPIError when the API call fails.
    Raises GeminiInvalidResponseError when the response is invalid.
    """

    if not settings.GEMINI_API_KEY:

        raise GeminiAPIError(
            "Gemini API key is not configured. "
            "Set GEMINI_API_KEY in the backend environment."
        )

    genai.configure(
        api_key=settings.GEMINI_API_KEY
    )

    model = genai.GenerativeModel(
        settings.GEMINI_MODEL,
        system_instruction=SYSTEM_INSTRUCTIONS,
    )

    prompt = _build_prompt(
        pr_title,
        pr_description,
        files,
    )

    try:

        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.2,
                response_mime_type="application/json",
            ),
        )

    except Exception as exc:

        raise GeminiAPIError(
            f"Gemini API call failed: {exc}"
        ) from exc

    if not getattr(response, "text", None):

        raise GeminiInvalidResponseError(
            "Gemini returned an empty response."
        )

    data = _extract_json(response.text)

    return _validate_and_normalize(data)
