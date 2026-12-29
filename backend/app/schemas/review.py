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
