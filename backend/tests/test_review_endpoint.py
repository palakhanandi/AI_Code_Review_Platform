from app.routers import review as review_router
from app.models.user import User
from app.services.github import client as github_client
from app.services.ml.inference import FilePrediction
from app.services.gemini import review_service
from app.utils.security import create_access_token


FAKE_PR_DETAIL = {
    "number": 1,
    "title": "Add login endpoint",
    "description": "Adds a new login endpoint",
    "author": "octocat",
    "base_branch": "main",
    "head_branch": "feature/login",
    "state": "open",
    "files": [
        {
            "filename": "auth.py",
            "status": "added",
            "additions": 10,
            "deletions": 0,
            "changes": 10,
            "patch": "+import os\n+os.system(user_cmd)\n+def login():\n+    pass",
        }
    ],
}


def test_run_review_end_to_end(client, auth_headers, monkeypatch, tmp_path, db_session, test_user):
    monkeypatch.setattr(github_client, "get_pull_request_detail", lambda *a, **k: FAKE_PR_DETAIL)

    def fake_gemini(*_args, **_kwargs):
        return {
            "summary": "Looks mostly fine, one security concern.",
            "issues": [
                {
                    "title": "Use of os.system",
                    "category": "Security",
                    "severity": "High",
                    "file": "auth.py",
                    "line": 2,
                    "evidence": "os.system(user_cmd)",
                    "description": "Shell command executed with unsanitized input.",
                    "suggestion": "Avoid os.system; use subprocess with a list of args.",
                }
            ],
            "overall_score": 65,
            "recommendations": ["Add tests"],
        }

    monkeypatch.setattr(review_router, "run_gemini_review", fake_gemini)
    monkeypatch.setattr(
        review_router,
        "predict_files",
        lambda *_args: ([FilePrediction("auth.py", 0.72, "vulnerable")], "huggingface_space"),
    )
    report_file = tmp_path / "report.pdf"
    report_file.write_bytes(b"%PDF-1.4 test report")
    monkeypatch.setattr(review_router, "generate_review_pdf", lambda *_args: str(report_file))

    resp = client.post(
        "/api/v1/review",
        json={"owner": "octocat", "repo": "hello-world", "pr_number": 1},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "completed"
    assert body["codebert"]["model_source"] == "huggingface_space"
    assert body["gemini_overall_score"] == 65
    assert any(i["file_path"] == "auth.py" for i in body["issues"])

    report_url = f"/api/v1/review/{body['id']}/report"
    no_token = client.get(report_url)
    assert no_token.status_code == 401

    download = client.get(report_url, headers=auth_headers)
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/pdf"
    assert download.content == report_file.read_bytes()

    other_user = User(
        github_id=67890,
        username="different-user",
        github_access_token="fake-github-token-2",
    )
    db_session.add(other_user)
    db_session.commit()
    other_headers = {
        "Authorization": f"Bearer {create_access_token(other_user.id, other_user.username)}"
    }
    forbidden_download = client.get(report_url, headers=other_headers)
    assert forbidden_download.status_code == 404


def test_run_review_empty_diff_returns_400(client, auth_headers, monkeypatch):
    empty_pr = {**FAKE_PR_DETAIL, "files": []}
    monkeypatch.setattr(github_client, "get_pull_request_detail", lambda *a, **k: empty_pr)

    resp = client.post(
        "/api/v1/review",
        json={"owner": "octocat", "repo": "hello-world", "pr_number": 2},
        headers=auth_headers,
    )
    assert resp.status_code == 400


def test_uploaded_code_uses_the_shared_review_pipeline(client, auth_headers, monkeypatch):
    monkeypatch.setattr(
        review_router,
        "predict_files",
        lambda *_args: ([FilePrediction("app.py", 0.28, "non_vulnerable")], "huggingface_space"),
    )
    monkeypatch.setattr(
        review_router,
        "run_gemini_review",
        lambda *_args: {
            "summary": "One supported security finding.",
            "issues": [
                {
                    "title": "Unsafe command",
                    "category": "Security",
                    "severity": "High",
                    "file": "app.py",
                    "line": 2,
                    "evidence": "os.system(user_input)",
                    "description": "User input is passed to a shell command.",
                    "suggestion": "Use an argument list and validate inputs.",
                }
            ],
            "overall_score": 55,
            "recommendations": [],
        },
    )

    response = client.post(
        "/api/v1/review/upload",
        files=[("files", ("app.py", b"def run(user_input):\n    os.system(user_input)\n", "text/x-python"))],
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["codebert"]["model_source"] == "huggingface_space"
    assert body["codebert"]["predicted_label"] == "non_vulnerable"
    assert body["issues"][0]["file_path"] == "app.py"
    assert body["issues"][0]["line_number"] == 2


def test_history_empty_for_new_user(client, auth_headers):
    resp = client.get("/api/v1/history", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_review_requires_auth(client):
    resp = client.post("/api/v1/review", json={"owner": "o", "repo": "r", "pr_number": 1})
    assert resp.status_code == 401
