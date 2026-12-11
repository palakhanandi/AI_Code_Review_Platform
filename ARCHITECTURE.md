# ARCHITECTURE.md

## 1. High-level pipeline

```
GitHub Authentication (OAuth)
        |
Repository Selection  (GET /github/repos)
        |
Pull Request Selection (GET /github/repos/{owner}/{repo}/pulls)
        |
GitHub API — Retrieve PR diff + changed files
        |
Code Preprocessing (trim per-file/total diff size, extract added lines)
        |
   -------------------------
   |                       |
   v                       v
CodeBERT Model         Gemini API
(bug/vulnerability      (contextual review: bugs, security,
 prediction per file)    performance, quality, maintainability)
   |                       |
   -----------+-----------
              v
     Hybrid Result Aggregation
     (app/services/review/aggregator.py)
              v
        Review Report
     (DB record + downloadable PDF)
              v
        Web Dashboard (React)
```

## 2. Component responsibilities

| Component | Responsibility | Location |
|---|---|---|
| GitHub Service | OAuth flow, repo/PR/diff retrieval, GitHub-specific error mapping | `backend/app/services/github/client.py` |
| CodeBERT Inference | Loads fine-tuned weights if present; otherwise a labelled demo heuristic. Never fabricates a "trained" result. | `backend/app/services/ml/inference.py` |
| Gemini Review Service | Builds the review prompt, calls Gemini, strictly validates the returned JSON | `backend/app/services/gemini/review_service.py` |
| Aggregator | Merges CodeBERT + Gemini findings, tags provenance (`codebert`/`gemini`/`combined`), sorts by severity | `backend/app/services/review/aggregator.py` |
| Report Generator | Renders a PDF summary of a completed review session | `backend/app/services/review/report_generator.py` |
| Review Router | Orchestrates the end-to-end pipeline per request, persists results | `backend/app/routers/review.py` |
| Frontend Dashboard | Repository/PR browsing, review triggering, results visualization, history | `frontend/src/pages/*` |
| ML Training Pipeline | Independent, offline fine-tuning of CodeBERT on CodeXGLUE/Devign | `ml/train.py`, `ml/evaluate.py` |

## 3. Data flow for one review

1. Frontend calls `POST /api/v1/review {owner, repo, pr_number}` with the
   user's JWT.
2. `review.py` fetches the PR's changed files + unified diffs from
   GitHub (`github/client.py`), enforcing `MAX_FILES_PER_REVIEW`,
   `MAX_DIFF_CHARS_PER_FILE`, and `MAX_TOTAL_DIFF_CHARS` limits.
3. A `ReviewSession` row is created with `status="running"`.
4. **CodeBERT branch**: for each file, the added lines of the diff are
   tokenized and passed through the model
   (`ml/inference.py::predict_files`), producing a
   vulnerable-probability per file. The branch is tagged
   `model_source = "trained"` only if real fine-tuned weights were
   found at startup; otherwise `"demo_fallback"`.
5. **Gemini branch**: the PR title/description and trimmed diffs are
   sent to Gemini with a system prompt requiring strict JSON output.
   The response is parsed and validated
   (`gemini/review_service.py::_validate_and_normalize`). If Gemini
   fails or returns invalid JSON, the review continues with CodeBERT's
   results alone and the failure is recorded transparently in
   `gemini_summary`.
6. **Aggregation**: `aggregator.py` produces a single, severity-sorted
   issue list. Each issue is tagged with exactly which
   component(s) produced it — never misattributed.
7. Results are persisted (`ReviewSession`, `ReviewIssue` rows) and
   returned to the frontend as `ReviewSessionOut`.
8. The frontend renders bug-prediction confidence, Gemini's summary and
   score, and the full issue list with severity/source badges and an
   expandable description + suggested fix. A PDF report can be
   generated/downloaded on demand.

## 4. Why a hybrid architecture

CodeBERT (fine-tuned on Devign) is a narrow, supervised classifier: fast,
consistent, and good at recognizing *patterns statistically associated*
with vulnerabilities in the training distribution, but it cannot explain
*why* something is a problem or reason about project-specific context.
Gemini is the opposite: it can reason contextually and explain issues in
natural language, but as a general-purpose LLM it has no dedicated,
benchmarked signal for defect classification. Combining both — and
clearly labelling which one produced each finding — gives the platform
both a quantitative, benchmarked signal and qualitative, explainable
feedback, without letting either component silently substitute for the
other's job.

## 5. Deployment topology

```
                +-------------+
                |   Browser   |
                +------+------+
                       |
                       v
             +-------------------+
             |  Frontend (nginx) |   :3000 -> :80
             |  React + Vite     |
             +---------+---------+
                       |  REST (JSON)
                       v
             +-------------------+
             |  Backend (FastAPI)|   :8000
             |  Uvicorn          |
             +----+---------+----+
                  |         |
        SQLAlchemy|         |httpx / PyGithub / google-generativeai
                  v         v
          +--------------+  +----------------+
          | PostgreSQL   |  |  External APIs |
          | :5432        |  |  GitHub, Gemini|
          +--------------+  +----------------+

  CodeBERT weights are loaded from a local volume/path
  (CODEBERT_MODEL_PATH), produced independently via ml/train.py
  in Google Colab and copied in — not trained inside this container.
```
