from datetime import datetime
from typing import Any

from pydantic import BaseModel, model_validator


class ReviewRequest(BaseModel):
    owner: str
    repo: str
    pr_number: int


class IssueOut(BaseModel):
    id: int
    source: str
    category: str
    severity: str
    title: str
    file_path: str | None = None
    line_number: int | None = None
    description: str | None = None
    suggestion: str | None = None

    class Config:
        from_attributes = True


class CodeBertResultOut(BaseModel):
    vulnerable_probability: float | None = None
    predicted_label: str | None = None
    model_source: str | None = None  # trained | huggingface_space | demo_fallback | unavailable | not_applicable
    per_file: list[dict] | None = None


class FindingExplanationOut(BaseModel):
    title: str
    category: str
    severity: str
    file: str | None = None
    line: int | None = None
    evidence: str = ""
    description: str = ""
    suggestion: str = ""
    technical_explanation: str = ""
    beginner_explanation: str = ""
    impact: str = ""
    priority: str = ""
    verification: str = ""
    corrected_code: str = ""


class ScoreExplanationOut(BaseModel):
    interpretation: str | None = None
    why: str | None = None
    strengths: list[str] = []
    weaknesses: list[str] = []
    improvements: list[str] = []


class QualityBreakdownOut(BaseModel):
    correctness: str | None = None
    readability: str | None = None
    maintainability: str | None = None
    security: str | None = None
    performance: str | None = None
    coding_practices: str | None = None


class FinalAssessmentOut(BaseModel):
    overall_quality: str | None = None
    key_issues: list[str] = []
    security_observations: str | None = None
    production_readiness: str | None = None
    first_action: str | None = None
    next_steps: list[str] = []


class GeminiReportOut(BaseModel):
    summary: str
    files_analyzed: list[str] = []
    issues: list[FindingExplanationOut] = []
    overall_score: int | None = None
    score_explanation: ScoreExplanationOut = ScoreExplanationOut()
    quality_breakdown: QualityBreakdownOut = QualityBreakdownOut()
    final_assessment: FinalAssessmentOut = FinalAssessmentOut()
    recommendations: list[str] = []

    @model_validator(mode="before")
    @classmethod
    def normalize_gemini_report_shapes(cls, value: Any) -> Any:
        """
        Accept both the current Gemini service payload and older stored reports.

        The service currently emits score_explanation/final_assessment as
        strings, while the API response uses structured objects for the UI.
        Normalize at the schema boundary so existing database JSON remains
        readable without a destructive migration.
        """
        if not isinstance(value, dict):
            return value

        data = dict(value)

        score = data.get("score_explanation")
        if isinstance(score, str):
            score_data = {"interpretation": score, "why": score}
        elif isinstance(score, dict):
            score_data = dict(score)
        else:
            score_data = {}

        score_data.setdefault("strengths", data.get("score_strengths") or [])
        score_data.setdefault("weaknesses", data.get("score_weaknesses") or data.get("score_improvement_areas") or [])
        score_data.setdefault("improvements", data.get("score_improvement_areas") or [])
        if not score_data.get("why"):
            score_data["why"] = (
                data.get("summary")
                or "A detailed score explanation was not stored for this review."
            )
        data["score_explanation"] = score_data

        quality = data.get("quality_breakdown")
        quality_data = dict(quality) if isinstance(quality, dict) else {}
        for key, label in (
            ("correctness", "correctness"),
            ("readability", "readability"),
            ("maintainability", "maintainability"),
            ("security", "security"),
            ("performance", "performance"),
            ("coding_practices", "coding practices"),
        ):
            if not isinstance(quality_data.get(key), str) or not quality_data[key].strip():
                quality_data[key] = (
                    f"No {label} assessment was stored for this review. "
                    "No conclusion can be drawn for this category from the missing assessment."
                )
        data["quality_breakdown"] = quality_data

        assessment = data.get("final_assessment")
        if isinstance(assessment, str):
            assessment_data = {"overall_quality": assessment}
        elif isinstance(assessment, dict):
            assessment_data = dict(assessment)
        else:
            assessment_data = {}

        readiness = data.get("production_readiness")
        if isinstance(readiness, dict):
            status = readiness.get("status")
            explanation = readiness.get("explanation")
            readiness_parts = [str(part).strip() for part in (status, explanation) if part]
            if readiness_parts:
                assessment_data.setdefault(
                    "production_readiness",
                    " — ".join(readiness_parts),
                )
        elif isinstance(readiness, str) and readiness.strip():
            assessment_data.setdefault("production_readiness", readiness.strip())

        recommendations = data.get("recommendations")
        if isinstance(recommendations, list) and recommendations:
            assessment_data.setdefault("first_action", recommendations[0])
            assessment_data.setdefault("next_steps", recommendations[1:])

        if not assessment_data.get("key_issues"):
            raw_issues = data.get("issues")
            if isinstance(raw_issues, list):
                assessment_data["key_issues"] = [
                    issue.get("title")
                    for issue in raw_issues
                    if isinstance(issue, dict) and issue.get("title")
                ]
            if not assessment_data["key_issues"]:
                assessment_data["key_issues"] = [
                    "No evidence-backed issues were confirmed in the stored review."
                ]

        if not assessment_data.get("overall_quality"):
            assessment_data["overall_quality"] = (
                data.get("summary")
                or "The final assessment was not stored with this review."
            )
        if not assessment_data.get("security_observations"):
            assessment_data["security_observations"] = (
                quality_data.get("security")
                or "Security observations are limited to the stored review evidence."
            )
        if not assessment_data.get("first_action"):
            assessment_data["first_action"] = (
                "Review the highest-priority evidence-backed finding and run a focused test."
            )
        if not isinstance(assessment_data.get("next_steps"), list):
            assessment_data["next_steps"] = []

        data["final_assessment"] = assessment_data
        return data


class ReviewSessionOut(BaseModel):
    id: int
    status: str
    error_message: str | None = None
    repository_full_name: str | None = None
    pr_number: int | None = None
    pr_title: str | None = None
    files_analyzed: int
    lines_changed: int
    codebert: CodeBertResultOut
    gemini_summary: str | None = None
    gemini_overall_score: int | None = None
    gemini_report: GeminiReportOut | None = None
    issues: list[IssueOut] = []
    created_at: datetime
    completed_at: datetime | None = None

    class Config:
        from_attributes = True


class ReviewHistoryItemOut(BaseModel):
    id: int
    repository_full_name: str
    pr_number: int
    pr_title: str
    status: str
    overall_score: int | None = None
    vulnerable_probability: float | None = None
    created_at: datetime

    class Config:
        from_attributes = True

