import json

import pytest

from app.services.gemini import review_service
from app.utils.errors import GeminiAPIError, GeminiInvalidResponseError


VALID_JSON = json.dumps(
    {
        "summary": "The PR introduces a minor SQL injection risk.",
        "issues": [
            {
                "title": "Possible SQL injection",
                "category": "Security",
                "severity": "High",
                "file": "app.py",
                "line": 10,
                "evidence": "cursor.execute(query)",
                "description": "String concatenation used to build a SQL query.",
                "suggestion": "Use parameterized queries.",
            }
        ],
        "overall_score": 72,
        "recommendations": ["Add input validation"],
    }
)


class FakeResponse:
    def __init__(self, text):
        self.text = text


def test_extract_json_strips_markdown_fences():
    fenced = f"```json\n{VALID_JSON}\n```"
    data = review_service._extract_json(fenced)
    assert data["overall_score"] == 72


def test_extract_json_invalid_raises():
    with pytest.raises(GeminiInvalidResponseError):
        review_service._extract_json("not json at all {{{")


def test_validate_and_normalize_clamps_score():
    data = json.loads(VALID_JSON)
    data["overall_score"] = 150
    result = review_service._validate_and_normalize(data)
    assert result["overall_score"] == 100


def test_validate_and_normalize_discards_unverifiable_findings():
    data = json.loads(VALID_JSON)
    data["issues"][0]["line"] = 99
    result = review_service._validate_and_normalize(
        data,
        [{"filename": "app.py", "source": "cursor.execute(query)\n"}],
    )
    assert result["issues"] == []


def test_validate_and_normalize_preserves_exact_evidence():
    data = json.loads(VALID_JSON)
    result = review_service._validate_and_normalize(
        data,
        [{"filename": "app.py", "source": "cursor.execute(query)\n"}],
    )
    assert result["issues"][0]["evidence"] == "cursor.execute(query)"


def test_validate_and_normalize_rejects_bad_category():
    data = json.loads(VALID_JSON)
    data["issues"][0]["category"] = "NotARealCategory"
    result = review_service._validate_and_normalize(data)
    # Falls back to a safe default category rather than crashing.
    assert result["issues"][0]["category"] == "Code Quality"


def test_run_gemini_review_no_api_key(monkeypatch):
    from app.config import get_settings

    get_settings.cache_clear()
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_settings.cache_clear()
    review_service.settings = get_settings()

    with pytest.raises(GeminiAPIError):
        review_service.run_gemini_review("title", "desc", [])

    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    get_settings.cache_clear()
    review_service.settings = get_settings()


def test_run_gemini_review_success(monkeypatch):
    monkeypatch.setattr(review_service.genai, "configure", lambda **_: None)

    class FakeModel:
        def __init__(self, *_args, **_kwargs):
            pass

        def generate_content(self, *_args, **_kwargs):
            return FakeResponse(VALID_JSON)

    monkeypatch.setattr(review_service.genai, "GenerativeModel", FakeModel)
    result = review_service.run_gemini_review("Fix bug", "desc", [{"filename": "app.py", "status": "modified", "patch": "@@ -9,1 +10,1 @@\n+cursor.execute(query)"}])
    assert result["overall_score"] == 72
    assert result["issues"][0]["category"] == "Security"
