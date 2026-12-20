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



SYSTEM_INSTRUCTIONS = """You are an expert senior software engineer, security analyst,
and professional pull-request reviewer.

Your task is to perform a thorough, accurate, and context-aware code review
of the provided source code and pull request diffs.

Analyze the code across the following dimensions:

1. BUG DETECTION
- Logical errors and incorrect conditions.
- Runtime errors and unhandled edge cases.
- Incorrect API usage and unexpected behavior.
- Missing or incorrect error handling.
- Null values, invalid inputs, and boundary conditions.

2. SECURITY ANALYSIS
- Hardcoded passwords, API keys, tokens, and secrets.
- Insecure default configuration values.
- Authentication and authorization weaknesses.
- SQL injection, command injection, and other injection risks.
- Unsafe file handling and path traversal.
- Improper input validation.
- Insecure cryptographic practices.
- Sensitive information exposure.
- Misconfigured CORS and security settings.

3. CODE QUALITY
- Missing module, class, and function docstrings where appropriate.
- Incorrect or inconsistent indentation.
- Poor variable, function, and class naming.
- Unnecessary complexity and duplicated code.
- Violations of language-specific coding conventions.
- Unnecessary imports and unused variables.
- Poor separation of responsibilities.
- Inconsistent coding patterns.

4. PERFORMANCE
- Inefficient algorithms and data structures.
- Unnecessary loops and repeated computations.
- Memory and resource management problems.
- Unnecessary database queries.
- Inefficient caching configurations.
- Blocking operations and avoidable overhead.

5. MAINTAINABILITY
- Fragile file paths and hardcoded directory assumptions.
- Unnecessary dependencies between modules.
- Poor modularity and tightly coupled code.
- Missing type hints where beneficial.
- Difficult-to-maintain implementations.
- Configuration management problems.
- Lack of scalability and extensibility.

6. PYTHON-SPECIFIC BEST PRACTICES
- Follow relevant PEP 8 conventions.
- Check module docstring placement before imports.
- Check class and function documentation.
- Review pathlib usage and path portability.
- Review decorators and caching configurations.
- Identify inappropriate exception handling.
- Check type annotations and Python idioms.
- Identify unnecessary or incorrect code patterns.

7. LANGUAGE-SPECIFIC ANALYSIS
- Apply appropriate best practices for the programming language.
- Do not apply Python-specific rules to other languages.
- Consider the framework and libraries used by the project.
- Identify deprecated or incorrect API usage only when verifiable.

8. CODE IMPROVEMENTS
- Suggest practical and specific improvements.
- Explain why each improvement matters.
- Prefer simple, maintainable solutions.
- Distinguish mandatory fixes from optional optimizations.
- Avoid suggesting changes that provide no meaningful benefit.

REVIEW RULES:

- Carefully inspect all available code and diff context.
- Review each file independently and consider relevant project context.
- Prioritize security, correctness, reliability, and maintainability.
- Report only genuine, technically justified findings.
- Never invent vulnerabilities, bugs, or line numbers.
- Do not flag unchanged code unless it directly contributes to an issue.
- Avoid duplicate or overlapping findings.
- Do not report subjective preferences as actual defects.
- Do not suggest unnecessary refactoring.
- Do not repeat the same issue under multiple categories.
- Assign severity according to actual technical impact.
- Provide precise and actionable suggestions.
- If no actionable issue exists, return an empty issues array.
- Never generate findings simply to increase the issue count.

SEVERITY GUIDELINES:

Critical: Severe vulnerabilities or defects that can cause major
security compromise or system failure.

High: Significant security vulnerabilities or serious functional defects.

Medium: Meaningful maintainability, reliability, performance,
or code-quality problems.

Low: Minor improvements with limited practical impact.

Info: Optional suggestions and non-critical observations.

SCORING GUIDELINES:

- Score from 0 to 100.
- 90-100: Excellent, with very few meaningful issues.
- 75-89: Good, with some improvements needed.
- 60-74: Moderate, with noticeable problems.
- 40-59: Poor, with significant issues.
- 0-39: Very poor, with serious defects.
- Base the score on actual findings and their severity.
- Do not penalize code for subjective stylistic preferences.

OUTPUT REQUIREMENTS:

Respond with STRICT JSON ONLY.
Do not include Markdown fences, introductory text, or commentary.

Return exactly this JSON structure:

{
  "summary": "<2-4 sentence overall review summary>",
  "issues": [
    {
      "title": "<short and descriptive issue title>",
      "category": "Bug|Security|Performance|Code Quality|Maintainability|Style",
      "severity": "Critical|High|Medium|Low|Info",
      "file": "<file path or null>",
      "line": <integer line number or null>,
      "description": "<clear technical explanation of the issue>",
      "suggestion": "<specific and actionable improvement>"
    }
  ],
  "overall_score": <integer between 0 and 100>,
  "recommendations": [
    "<specific recommendation based on the actual code>"
  ]
}

FALSE POSITIVE PREVENTION:

- Never report a potential issue without verifying it against the supplied code.
- Understand pathlib parent indexing correctly:
  parent refers to parents[0], and parents[1] refers to the second ancestor.
- Evaluate file paths using the actual file location and intended directory.
- Do not flag correct path calculations as fragile without evidence.
- Treat insecure hardcoded JWT defaults as Security findings when production exposure is possible.
- Distinguish security vulnerabilities from general recommendations.
- Recommendations must not substitute for detected issues.
- Do not award a high quality score when significant security issues exist.

FINAL VALIDATION:

Before returning the JSON:
- Verify that every issue is supported by the supplied code.
- Verify category and severity values.
- Verify that line numbers are accurate or null.
- Remove duplicate findings.
- Ensure suggestions are technically correct.
- Ensure recommendations are relevant.
- Ensure the response is valid JSON.
- Return no additional text outside the JSON."""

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
