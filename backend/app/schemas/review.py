from datetime import datetime
from pydantic import BaseModel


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
