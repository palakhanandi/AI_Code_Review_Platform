from app.routers import review as review_router
from app.services.github import client as github_client
from app.services.gemini import review_service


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


def test_run_review_end_to_end(client, auth_headers, monkeypatch):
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
                    "description": "Shell command executed with unsanitized input.",
                    "suggestion": "Avoid os.system; use subprocess with a list of args.",
                }
            ],
            "overall_score": 65,
            "recommendations": ["Add tests"],
        }

    monkeypatch.setattr(review_router, "run_gemini_review", fake_gemini)

    resp = client.post(
        "/api/v1/review",
        json={"owner": "octocat", "repo": "hello-world", "pr_number": 1},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "completed"
    assert body["codebert"]["model_source"] in ("trained", "demo_fallback")
    assert body["gemini_overall_score"] == 65
    assert any(i["file_path"] == "auth.py" for i in body["issues"])


def test_run_review_empty_diff_returns_400(client, auth_headers, monkeypatch):
    empty_pr = {**FAKE_PR_DETAIL, "files": []}
    monkeypatch.setattr(github_client, "get_pull_request_detail", lambda *a, **k: empty_pr)

    resp = client.post(
        "/api/v1/review",
        json={"owner": "octocat", "repo": "hello-world", "pr_number": 2},
        headers=auth_headers,
    )
    assert resp.status_code == 400


def test_history_empty_for_new_user(client, auth_headers):
    resp = client.get("/api/v1/history", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json() == []


def test_review_requires_auth(client):
    resp = client.post("/api/v1/review", json={"owner": "o", "repo": "r", "pr_number": 1})
    assert resp.status_code == 401
