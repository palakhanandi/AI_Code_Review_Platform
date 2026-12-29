from app.services.ml.inference import FilePrediction
from app.services.review.aggregator import aggregate


def test_aggregate_codebert_only_does_not_invent_source_issue():
    predictions = [FilePrediction(filename="a.py", vulnerable_probability=0.9, predicted_label="vulnerable")]
    issues, stats = aggregate(predictions, "trained", None)
    assert issues == []
    assert stats["codebert_flagged_files"] == 1


def test_aggregate_gemini_only():
    gemini_result = {
        "issues": [
            {
                "title": "Unused variable",
                "category": "Code Quality",
                "severity": "Low",
                "file": "b.py",
                "line": 5,
                "evidence": "value = 1",
                "description": "desc",
                "suggestion": "remove it",
            }
        ]
    }
    issues, stats = aggregate([], "trained", gemini_result)
    assert len(issues) == 1
    assert issues[0].source == "gemini"


def test_aggregate_marks_combined_when_both_flag_same_file():
    predictions = [FilePrediction(filename="a.py", vulnerable_probability=0.7, predicted_label="vulnerable")]
    gemini_result = {
        "issues": [
            {
                "title": "Command injection",
                "category": "Security",
                "severity": "High",
                "file": "a.py",
                "line": 12,
                "evidence": "run(command)",
                "description": "desc",
                "suggestion": "fix",
            }
        ]
    }
    issues, _stats = aggregate(predictions, "trained", gemini_result)
    sources = {i.file_path: i.source for i in issues}
    assert sources["a.py"] == "combined"


def test_aggregate_sorted_by_severity():
    gemini_result = {
        "issues": [
            {"title": "t1", "category": "Style", "severity": "Low", "file": "x.py", "line": 1, "evidence": "x = 1", "description": "", "suggestion": ""},
            {"title": "t2", "category": "Security", "severity": "Critical", "file": "y.py", "line": 2, "evidence": "run(x)", "description": "", "suggestion": ""},
        ]
    }
    issues, _stats = aggregate([], "trained", gemini_result)
    assert issues[0].severity == "Critical"
    assert issues[1].severity == "Low"


def test_aggregate_empty_inputs_returns_no_issues():
    issues, stats = aggregate([], "trained", None)
    assert issues == []
    assert stats["total_issues"] == 0
