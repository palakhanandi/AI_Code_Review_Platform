
"""
Gemini-based contextual code review service.

Generates detailed, human-readable code review reports with:
- Overall quality score and explanation.
- Code quality breakdown.
- Detailed issue descriptions and impacts.
- Evidence-backed findings.
- Practical fixes and priorities.
- Beginner-friendly explanations.
- Final assessment and recommendations.
"""

from __future__ import annotations

import json
import re
from typing import Any

import google.generativeai as genai

from app.config import get_settings
from app.utils.errors import (
    GeminiAPIError,
    GeminiInvalidResponseError,
)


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

ALLOWED_PRIORITIES = {
    "Fix immediately",
    "Fix before production",
    "Recommended",
    "Optional",
}

ALLOWED_READINESS_STATUSES = {
    "Ready",
    "Needs Improvement",
    "Not Ready",
    "Cannot Determine",
}


SYSTEM_INSTRUCTIONS = """
You are an expert senior software engineer, application security
analyst, and professional AI code reviewer.

Your task is to analyze the actual submitted source code and produce
a detailed report that developers and beginners can understand.

==================================================
1. REVIEW OBJECTIVES
==================================================

Analyze code for:

BUGS:
- Logical errors.
- Incorrect conditions.
- Runtime errors.
- Unhandled exceptions.
- Invalid API usage.
- Incorrect input handling.
- Edge cases.

SECURITY:
- Hardcoded credentials and secrets.
- Insecure JWT configuration.
- Authentication and authorization weaknesses.
- SQL injection and other injection risks.
- Unsafe file operations.
- Path traversal.
- Sensitive information exposure.
- Insecure configuration defaults.

CODE QUALITY:
- Readability.
- Naming conventions.
- Code organization.
- Duplicate code.
- Unnecessary imports.
- Incorrect indentation.
- Language-specific best practices.

PERFORMANCE:
- Inefficient algorithms.
- Unnecessary loops.
- Repeated computations.
- Excessive database operations.
- Memory inefficiencies.
- Incorrect caching.

MAINTAINABILITY:
- Fragile assumptions.
- Poor modularity.
- Unnecessary complexity.
- Difficult-to-maintain implementations.
- Missing useful type hints.

==================================================
2. ACCURACY AND FALSE-POSITIVE PREVENTION
==================================================

These rules are mandatory:

- Analyze the actual submitted source.
- Never invent a vulnerability or defect.
- Never fabricate line numbers.
- Never report an issue without supporting evidence.
- Do not flag correct code as incorrect.
- Do not duplicate findings.
- Distinguish confirmed problems from potential risks.
- Do not present optional improvements as bugs.
- Do not assume directory structures that are not provided.
- If context is insufficient, explain the limitation.
- If no genuine issue is found, return an empty issues list.

IMPORTANT PATH VALIDATION EXAMPLE:

For this project, config.py is located at:

backend/app/config.py

Therefore:

Path(__file__).resolve().parents[0]
points to backend/app

Path(__file__).resolve().parents[1]
points to backend

Consequently:

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"

is CORRECT for this directory structure.

Never report this implementation as incorrect.

Only report path problems when the actual directory structure
and code provide evidence of an incorrect path.

==================================================
3. GEMINI QUALITY SCORE
==================================================

Return an overall_score between 0 and 100.

The score represents your overall assessment of:

- Code correctness.
- Readability.
- Maintainability.
- Code organization.
- Reliability.
- Coding practices.
- Security-related code quality.

The score is NOT a security guarantee.

Use these interpretation ranges:

90-100: Excellent
75-89: Good
60-74: Moderate
40-59: Poor
0-39: Very Poor

Explain the following:

1. What the score represents.
2. Why the code received this score.
3. What the developer did correctly.
4. What weaknesses reduced the score.
5. What improvements could increase the score.

Do not automatically assign a high score.

Do not reduce the score for minor stylistic preferences unless
they meaningfully affect code quality.

Do not invent separate numerical category scores.

==================================================
4. QUALITY BREAKDOWN
==================================================

Provide understandable explanations for:

- Readability.
- Maintainability.
- Security.
- Performance.
- Coding practices.

For every dimension:

Explain what was observed and why it matters.

If a dimension cannot be meaningfully assessed from the
submitted code, explicitly mention that limitation.

==================================================
5. DETAILED ISSUE EXPLANATIONS
==================================================

Every issue must contain:

- title
- category
- severity
- file
- line
- description
- evidence
- simple_explanation
- why_it_matters
- potential_impact
- suggestion
- priority

Explain every issue in simple English.

DESCRIPTION:
Explain the actual technical problem.

EVIDENCE:
Show the relevant code or exact evidence supporting the finding.
Never fabricate code evidence.

SIMPLE EXPLANATION:
Explain the problem as if the reader is a beginner.

WHY IT MATTERS:
Explain why the issue should be addressed.

POTENTIAL IMPACT:
Describe realistic consequences if the issue remains unfixed.

SUGGESTION:
Provide a specific technical solution.

PRIORITY:
Explain how urgently the developer should address it.

==================================================
6. SEVERITY CLASSIFICATION
==================================================

Critical:
Severe security or functional problems requiring immediate action.

High:
Significant security or functional problems.

Medium:
Meaningful reliability, maintainability, or performance problems.

Low:
Minor issues with limited impact.

Info:
Optional improvements or useful observations.

Do not exaggerate severity.

==================================================
7. RECOMMENDATIONS
==================================================

Recommendations must be specific to the submitted code.

For each recommendation, provide a practical action.

Explain:
- What should be improved.
- Why the improvement is useful.
- What benefit the developer receives.
- Its priority.

Avoid repeating the same recommendation multiple times.

==================================================
8. PRODUCTION READINESS
==================================================

Evaluate whether the submitted code appears suitable for production.

Use one of these statuses:

Ready
Needs Improvement
Not Ready
Cannot Determine

Consider:
- Security risks.
- Reliability.
- Configuration.
- Error handling.
- Maintainability.

IMPORTANT:
Reviewing one file is not sufficient to guarantee that an
entire application is production-ready.

If the review covers only one file, clearly state that
the assessment is limited to that file.

==================================================
9. CODEBERT SEPARATION
==================================================

CodeBERT vulnerability prediction is performed separately
by the application's ML service.

Do not invent:
- CodeBERT predictions.
- Vulnerability probabilities.
- Model confidence.
- Model source.

Do not claim that Gemini's quality score is equivalent
to CodeBERT's vulnerability probability.

==================================================
10. REQUIRED JSON OUTPUT
==================================================

Return STRICT JSON ONLY.

Use exactly this structure:

{
    "summary": "Overall review summary.",
    "overall_score": 0,
    "score_explanation": "Detailed explanation of what the score means and why it was assigned.",
    "score_strengths": [
        "Specific strengths identified in the submitted code."
    ],
    "score_improvement_areas": [
        "Specific weaknesses that reduced the score."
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
            "category": "Security",
            "severity": "High",
            "file": "filename.py",
            "line": 1,
            "description": "Technical explanation.",
            "evidence": "Exact code evidence.",
            "simple_explanation": "Beginner-friendly explanation.",
            "why_it_matters": "Why this issue matters.",
            "potential_impact": "Possible consequences.",
            "suggestion": "Specific technical solution.",
            "priority": "Fix before production"
        }
    ],
    "recommendations": [
        "Specific actionable recommendation with its reason and benefit."
    ],
    "final_assessment": "Detailed overall conclusion.",
    "production_readiness": {
        "status": "Needs Improvement",
        "explanation": "Explain the assessment and its limitations."
    }
}

FRAMEWORK AND LANGUAGE-SPECIFIC ANALYSIS:

Automatically identify the programming language, framework,
libraries, and APIs used in the submitted code.

Detect relevant:
- Deprecated APIs and methods.
- Outdated framework practices.
- Language-specific coding mistakes.
- Framework-specific best practices.
- Compatibility and maintainability concerns.
- Security and performance issues.

Examples:

FastAPI:
Detect deprecated @app.on_event startup/shutdown handlers.
Recommend lifespan context managers.

Python:
Detect unsafe eval(), mutable default arguments,
and other relevant Python pitfalls.

React:
Detect deprecated lifecycle methods and unsafe patterns.

Java:
Detect deprecated APIs, resource leaks, and unsafe practices.

SQL:
Detect injection risks and inefficient queries.

IMPORTANT:
- Apply checks only when relevant to the submitted code.
- Do not report unrelated framework rules.
- Verify evidence before reporting an issue.
- Explain the impact and provide a practical fix.
- Do not classify every deprecated API as a security vulnerability.


==================================================
11. FINAL VALIDATION
==================================================

Before returning:

- Ensure valid JSON.
- Include all required fields.
- Use only allowed categories.
- Use only allowed severity values.
- Use accurate line numbers or null.
- Provide evidence for every finding.
- Avoid duplicate findings.
- Keep explanations meaningful.
- Avoid generic filler.
- Do not confuse quality score with security confidence.
- Do not claim that model predictions prove code is secure.
- Do not claim that reviewing one file validates an entire app.

Return JSON only. No Markdown fences or additional text.
"""


def _file_evidence(file_data: dict) -> dict[int, str]:
    """Build verifiable source lines from an uploaded file or unified diff."""
    source = file_data.get("source")
    if isinstance(source, str):
        return {number: line for number, line in enumerate(source.splitlines(), 1)}
    result: dict[int, str] = {}
    line_number = 0
    for line in (file_data.get("patch") or "").splitlines():
        if line.startswith("@@"):
            match = re.search(r"\+(\d+)(?:,\d+)?", line)
            if match:
                line_number = int(match.group(1))
        elif line.startswith(("+++", "---", "\\")):
            continue
        elif line.startswith("+") or line.startswith(" "):
            result[line_number] = line[1:]
            line_number += 1
        elif line.startswith("-"):
            continue
    return result


def _build_prompt(
    pr_title: str,
    pr_description: str,
    files: list[dict],
) -> str:
    """
    Build the Gemini review prompt.

    Supports both uploaded source files and GitHub PR diffs.
    """

    parts = [
        f"Review Title: {pr_title}",
        f"Description: {pr_description or '(none provided)'}",
        "",
        "Analyze the following submitted code.",
        "Use evidence from the actual supplied content.",
        "Do not invent missing project context.",
        "",
    ]

    for file_data in files:

        if not isinstance(file_data, dict):
            continue

        filename = file_data.get("filename", "unknown")
        status = file_data.get("status", "uploaded")

        content = (
            file_data.get("content")
            or file_data.get("patch")
        )

        if not content:
            content = "(No textual source or diff available.)"

        content = str(content)

        parts.append(
            f"\n--- FILE: {filename} ---\n"
            f"STATUS: {status}\n"
            f"CONTENT:\n{content}\n"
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

    text = re.sub(
        r"\s*```$",
        "",
        text,
    )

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


def _safe_text(
    value: Any,
    default: str = "",
) -> str:
    """Convert response values into safe text."""

    if isinstance(value, str):
        return value[:4000]

    if value is None:
        return default

    return str(value)[:4000]


def _safe_string_list(
    value: Any,
    limit: int = 20,
) -> list[str]:
    """Normalize a list of text values."""

    if not isinstance(value, list):
        return []

    result = []

    for item in value[:limit]:

        if isinstance(item, str) and item.strip():
            result.append(item.strip()[:4000])

        elif isinstance(item, dict):
            # Preserve compatibility if Gemini accidentally
            # returns a recommendation object.
            title = _safe_text(item.get("title"))
            explanation = _safe_text(item.get("explanation"))
            benefit = _safe_text(item.get("benefit"))

            combined = " - ".join(
                part for part in [title, explanation, benefit]
                if part
            )

            if combined:
                result.append(combined[:4000])

    return result


def _validate_and_normalize(
    data: dict[str, Any],
    files: list[dict] | None = None,
) -> dict[str, Any]:
    """Validate and normalize the expanded Gemini report."""

    if not isinstance(data, dict):

        raise GeminiInvalidResponseError(
            "Gemini response was not a JSON object."
        )

    summary = data.get("summary")

    if not isinstance(summary, str) or not summary.strip():

        raise GeminiInvalidResponseError(
            "Gemini response is missing a valid summary."
        )

    raw_issues = data.get("issues", [])

    if not isinstance(raw_issues, list):

        raise GeminiInvalidResponseError(
            "Gemini issues must be a list."
        )

    issues = []
    source_by_file = {
        str(file.get("filename")): _file_evidence(file)
        for file in (files or [])
    }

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

        filename = item.get("file")
        evidence = _safe_text(item.get("evidence"))
        if files is not None:
            actual_line = source_by_file.get(str(filename), {}).get(line) if line else None
            if not actual_line or evidence != actual_line:
                continue

        priority = _safe_text(
            item.get("priority"),
            "Recommended",
        )

        if priority not in ALLOWED_PRIORITIES:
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
                    filename
                    if isinstance(filename, str)
                    else None
                ),

                "line": line,

                "description": _safe_text(
                    item.get("description")
                ),

                "evidence": _safe_text(
                    evidence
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

    recommendations = _safe_string_list(
        data.get("recommendations", [])
    )

    strengths = _safe_string_list(
        data.get("score_strengths", []),
        limit=15,
    )

    improvement_areas = _safe_string_list(
        data.get("score_improvement_areas", []),
        limit=15,
    )

    readiness = data.get("production_readiness")

    if not isinstance(readiness, dict):
        readiness = {}

    readiness_status = readiness.get("status")

    if readiness_status not in ALLOWED_READINESS_STATUSES:
        readiness_status = "Cannot Determine"

    return {
        # Existing response fields.
        # Keep these keys to avoid breaking existing consumers.
        "summary": summary[:4000],

        "issues": issues,

        "overall_score": score,

        "recommendations": recommendations,

        # Detailed report fields.
        "score_explanation": _safe_text(
            data.get("score_explanation")
        ),

        "score_strengths": strengths,

        "score_improvement_areas": improvement_areas,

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

    Raises:
        GeminiAPIError:
            When the Gemini API call fails.

        GeminiInvalidResponseError:
            When Gemini returns an invalid response.
    """

    if not settings.GEMINI_API_KEY:

        raise GeminiAPIError(
            "Gemini API key is not configured. "
            "Set GEMINI_API_KEY in the backend environment."
        )

    if not files:

        raise GeminiInvalidResponseError(
            "No source files were provided for review."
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

    return _validate_and_normalize(data, files)

