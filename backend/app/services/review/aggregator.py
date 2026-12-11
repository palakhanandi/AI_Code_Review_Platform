"""
Hybrid result aggregation.

Combines CodeBERT's per-file vulnerability probabilities with Gemini's
structured issue list into a single review, tagging every finding with the
component that actually produced it ("codebert", "gemini", or "combined"
when both signals agree on the same file). Never claims a finding came from
a model that didn't produce it.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.services.ml.inference import FilePrediction

VULNERABLE_THRESHOLD = 0.5


@dataclass
class AggregatedIssue:
    source: str  # codebert | gemini | combined
    category: str
    severity: str
    title: str
    file_path: str | None
    line_number: int | None
    description: str
    suggestion: str


def _severity_from_probability(prob: float) -> str:
    if prob >= 0.85:
        return "Critical"
    if prob >= 0.65:
        return "High"
    if prob >= 0.5:
        return "Medium"
    return "Low"


def aggregate(
    codebert_predictions: list[FilePrediction],
    codebert_model_source: str,
    gemini_result: dict | None,
) -> tuple[list[AggregatedIssue], dict]:
    """Returns (issues, summary_stats)."""
    issues: list[AggregatedIssue] = []

    flagged_files_by_codebert = {
        p.filename for p in codebert_predictions if p.predicted_label == "vulnerable"
    }

    # 1. CodeBERT findings — one issue per file predicted vulnerable.
    for pred in codebert_predictions:
        if pred.predicted_label != "vulnerable":
            continue
        confidence_note = (
            "from the fine-tuned CodeBERT model"
            if codebert_model_source == "trained"
            else "from the DEMO heuristic fallback (no trained model weights were loaded — "
            "see ml/TRAINING_GUIDE.md)"
        )
        issues.append(
            AggregatedIssue(
                source="codebert",
                category="Bug",
                severity=_severity_from_probability(pred.vulnerable_probability),
                title=f"Potential vulnerability/defect pattern in {pred.filename}",
                file_path=pred.filename,
                line_number=None,
                description=(
                    f"The bug-prediction component flagged the changes in this file as "
                    f"potentially vulnerable/defective with probability "
                    f"{pred.vulnerable_probability:.2f} ({confidence_note})."
                ),
                suggestion="Review this file closely for logic errors, unsafe operations, or missing validation.",
            )
        )

    # 2. Gemini findings, marked "combined" if CodeBERT independently
    #    flagged the same file, else "gemini".
    if gemini_result:
        for item in gemini_result.get("issues", []):
            same_file_flagged = item.get("file") in flagged_files_by_codebert
            issues.append(
                AggregatedIssue(
                    source="combined" if same_file_flagged else "gemini",
                    category=item["category"],
                    severity=item["severity"],
                    title=item["title"],
                    file_path=item.get("file"),
                    line_number=item.get("line"),
                    description=item.get("description", ""),
                    suggestion=item.get("suggestion", ""),
                )
            )

    severity_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Info": 4}
    issues.sort(key=lambda i: severity_order.get(i.severity, 5))

    stats = {
        "total_issues": len(issues),
        "critical": sum(1 for i in issues if i.severity == "Critical"),
        "high": sum(1 for i in issues if i.severity == "High"),
        "medium": sum(1 for i in issues if i.severity == "Medium"),
        "low": sum(1 for i in issues if i.severity == "Low"),
        "info": sum(1 for i in issues if i.severity == "Info"),
        "codebert_flagged_files": len(flagged_files_by_codebert),
    }
    return issues, stats
