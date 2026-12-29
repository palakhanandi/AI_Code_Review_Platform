from types import SimpleNamespace

from app.services.review import report_generator


def test_generate_review_pdf_includes_review_sections(tmp_path, monkeypatch):
    monkeypatch.setattr(report_generator, "REPORTS_DIR", str(tmp_path))
    session = SimpleNamespace(
        id=14,
        files_analyzed=1,
        lines_changed=3,
        codebert_model_source="huggingface_space",
        codebert_vulnerable_probability=0.73,
        codebert_predicted_label="vulnerable",
        gemini_summary="One evidence-backed issue was found.",
        gemini_overall_score=62,
        gemini_raw_response={
            "files_analyzed": ["app.py"],
            "score_explanation": {"why": "The submitted code contains one significant weakness."},
            "quality_breakdown": {"security": "An unsafe command invocation is present."},
            "issues": [
                {
                    "title": "Unsafe command execution",
                    "file": "app.py",
                    "evidence": "os.system(user_input)",
                    "technical_explanation": "Untrusted text reaches a shell command.",
                    "beginner_explanation": "User input is run as a system command.",
                    "impact": "An attacker may execute commands.",
                    "verification": "Test with shell metacharacters and confirm they remain data.",
                }
            ],
            "recommendations": ["Use a safe argument list."],
            "final_assessment": {
                "security_observations": "The finding is supported by the quoted source line.",
                "production_readiness": "Review the security issue before deployment.",
            },
        },
    )
    issue = SimpleNamespace(
        severity="High",
        category="Security",
        source="gemini",
        file_path="app.py",
        title="Unsafe command execution",
        line_number=12,
        description="Untrusted input reaches os.system.",
        suggestion="Use subprocess with an argument list.",
    )

    pdf_path = report_generator.generate_review_pdf(
        session,
        [issue],
        "owner/repo",
        "Example change",
        14,
    )

    with open(pdf_path, "rb") as generated:
        assert generated.read(8).startswith(b"%PDF-")
