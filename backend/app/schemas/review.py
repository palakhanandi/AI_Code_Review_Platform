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
    model_source: str | None = None  # "trained" | "demo_fallback"
    per_file: list[dict] | None = None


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
