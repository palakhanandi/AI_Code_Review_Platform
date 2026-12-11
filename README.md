# AI Code Review & Bug Prediction Platform

A hybrid AI code-review system that integrates GitHub repositories and
pull requests with a **CodeBERT** bug/vulnerability-prediction model and
the **Gemini API** for contextual code review — built as a final-year
B.E. Electronics & Telecommunication Engineering project.

> **Academic accuracy notice**: CodeBERT is used here specifically for
> the trained defect/vulnerability-prediction task (fine-tuned on
> CodeXGLUE/Devign), not as a general-purpose reviewer. Gemini provides
> contextual, natural-language review. No dataset statistics or model
> metrics are fabricated anywhere in this repo — see
> `PROJECT_REPORT.md` §13 for how to fill in real results after
> training.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Technology Stack](#technology-stack)
- [AI Models](#ai-models)
- [Dataset](#dataset)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Environment Variables](#environment-variables)
- [Database Setup](#database-setup)
- [CodeBERT Training](#codebert-training)
- [Running the Backend](#running-the-backend)
- [Running the Frontend](#running-the-frontend)
- [Docker Setup](#docker-setup)
- [Testing](#testing)
- [API Documentation](#api-documentation)
- [Screenshots](#screenshots)
- [Future Scope](#future-scope)
- [Limitations](#limitations)
- [Research Contribution](#research-contribution)

## Overview

The platform lets a developer sign in with GitHub, pick a repository and
an open pull request, and run a hybrid AI review that:

1. Runs a fine-tuned **CodeBERT** classifier over the PR's changed code
   to estimate a vulnerability/defect probability per file.
2. Sends the PR's diff and description to **Gemini**, which returns a
   structured review: bugs, security issues, performance concerns, code
   smells, and maintainability suggestions.
3. **Aggregates** both signals into one severity-sorted issue list,
   clearly labelling which component (CodeBERT / Gemini / both)
   produced each finding.
4. Displays the result in a professional dashboard with a diff viewer,
   review history, and a downloadable PDF report.

## Features

- GitHub OAuth login, repository browsing, and pull-request selection
- Real unified-diff retrieval and rendering with AI-finding highlights
- CodeBERT-based bug/vulnerability prediction (with a transparent,
  clearly-labelled demo fallback when no trained weights are present)
- Gemini-powered structured code review (JSON-validated, schema-checked)
- Hybrid result aggregation with provenance tagging
- Review history, PDF report export, dark/light theme
- Rate limiting, structured error handling, JWT auth
- Full ML training/evaluation pipeline for CodeBERT on CodeXGLUE/Devign
- Dockerized backend, frontend, and PostgreSQL

## Architecture

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the full pipeline diagram,
component responsibilities, data flow, and deployment topology.

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, PostgreSQL |
| ML | PyTorch, Hugging Face Transformers, CodeBERT |
| AI Review | Google Gemini API |
| Frontend | React, Vite, Tailwind CSS |
| Auth | GitHub OAuth, JWT |
| Infra | Docker, Docker Compose |
| Testing | Pytest |

## AI Models

- **CodeBERT** (`microsoft/codebert-base`) — fine-tuned with a binary
  classification head for vulnerability/defect prediction. Training
  pipeline: [`ml/`](ml/). See [`ml/TRAINING_GUIDE.md`](ml/TRAINING_GUIDE.md).
- **Gemini** (`gemini-1.5-flash` by default, configurable) — contextual
  natural-language code review via the `google-generativeai` SDK. See
  [`backend/app/services/gemini/review_service.py`](backend/app/services/gemini/review_service.py).

## Dataset

**CodeXGLUE Defect Detection**, built from **Devign**
(https://github.com/microsoft/CodeXGLUE/tree/main/Code-Code/Defect-detection),
loaded via the Hugging Face `datasets` library. Official
train/validation/test splits are used as-is — no synthetic samples. See
[`PROJECT_REPORT.md`](PROJECT_REPORT.md) §7.

## Project Structure

```
ai-code-review-platform/
    backend/            FastAPI application
        app/
            models/         SQLAlchemy models
            schemas/        Pydantic schemas
            routers/        API endpoints (auth, github, review)
            services/
                github/     GitHub OAuth + API client
                gemini/     Gemini review service
                ml/         CodeBERT inference wrapper
                review/     Aggregation + PDF report generation
            utils/          JWT/security helpers, error types
        tests/          Pytest test suite
        requirements.txt
    ml/                 CodeBERT training pipeline (standalone)
        config.py
        preprocessing/
        train.py
        evaluate.py
        predict.py
        TRAINING_GUIDE.md
        saved_model/    (empty until you train — see guide)
        results/        (generated by evaluate.py)
    frontend/           React + Vite + Tailwind dashboard
        src/
            pages/
            components/
            layouts/
            context/
            api/
    docker/             Dockerfiles + nginx config
    docs/               (reserved for screenshots, diagrams)
    tests/              (reserved for cross-cutting/integration tests)
    docker-compose.yml
    .env.example
    ARCHITECTURE.md
    API.md
    SECURITY.md
    PROJECT_REPORT.md
    TRAINING_GUIDE.md   -> see ml/TRAINING_GUIDE.md
```

## Installation

Prerequisites: Python 3.11+, Node.js 20+, PostgreSQL 16 (or use Docker
Compose for all of this at once — see [Docker Setup](#docker-setup)).

```bash
git clone <your-repo-url>
cd ai-code-review-platform
cp .env.example .env
cp .env.example backend/.env   # backend reads its own .env for local (non-Docker) runs
cp frontend/.env.example frontend/.env
```

Fill in `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GEMINI_API_KEY`, and
`JWT_SECRET` in `.env` / `backend/.env` (see
[Environment Variables](#environment-variables)).

## Environment Variables

See [`.env.example`](.env.example) for the full list with comments.
Required for full functionality:

| Variable | Purpose |
|---|---|
| `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` | GitHub OAuth App credentials ([create one here](https://github.com/settings/developers)) |
| `GITHUB_REDIRECT_URI` | Must exactly match the OAuth App's callback URL |
| `GEMINI_API_KEY` | From [Google AI Studio](https://ai.google.dev/) |
| `JWT_SECRET` | Any long random string (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `DATABASE_URL` | PostgreSQL connection string (or SQLite for quick local testing) |
| `CODEBERT_MODEL_PATH` | Where the backend looks for fine-tuned weights (default `../ml/saved_model`) |

Without `GITHUB_CLIENT_ID`/`SECRET` or `GEMINI_API_KEY`, those specific
features fail with a clear, documented error rather than pretending to
work — the rest of the app (e.g. the CodeBERT demo-fallback path) still
runs.

## Database Setup

With Docker Compose, PostgreSQL is provisioned automatically. For a
manual setup:

```sql
CREATE DATABASE ai_code_review;
```

Tables are created automatically on backend startup via
`init_db()` (`backend/app/database.py`). For schema evolution beyond the
initial version, introduce Alembic migrations (`backend/alembic/`) as
the project grows — the current version uses `Base.metadata.create_all`
for simplicity, which is sufficient for a first deployment but not for
in-place schema changes on existing data.

## CodeBERT Training

Full walkthrough: [`ml/TRAINING_GUIDE.md`](ml/TRAINING_GUIDE.md)
(designed to be followed in Google Colab, step by step, from opening a
notebook to placing the trained model into `ml/saved_model/`).

Quick summary:
```bash
cd ml
pip install -r requirements.txt
python train.py       # fine-tunes CodeBERT, saves to ml/saved_model/
python evaluate.py    # computes real metrics + plots to ml/results/
```

## Running the Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` for interactive Swagger docs.

## Running the Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`.

## Docker Setup

```bash
cp .env.example .env   # fill in secrets first
docker compose up --build
```

This starts PostgreSQL (`:5432`), the backend (`:8000`), and the
frontend (`:3000`). If you haven't trained a CodeBERT model yet,
`ml/saved_model/` will be empty and the backend automatically runs in
its clearly-labelled demo-fallback mode for bug prediction — everything
else (GitHub integration, Gemini review, dashboard) works normally
provided the corresponding API keys are set.

## Testing

Backend:
```bash
cd backend
pip install -r requirements.txt
pytest -v
```

Covers: authentication/JWT, GitHub service (mocked, no real API calls),
Gemini service (mocked), CodeBERT inference (demo-fallback path),
review aggregation logic, and a full end-to-end `/review` endpoint test.

Frontend: component tests are not included in this iteration (noted
honestly rather than stubbed with fake passing tests) — `npm run build`
and manual QA are the current verification path. See
[Test/Build Status](#test-build-status-see-final-message) for exactly
what was verified in this environment versus what needs verification on
your machine.

## API Documentation

See [`API.md`](API.md) for a quick reference, or run the backend and
visit `/docs` (Swagger) / `/redoc`.

## Screenshots

_Reserved — add screenshots of the Dashboard, Review Results, and Diff
Viewer pages here once you run the app locally (`docs/screenshots/`)._

## Future Scope

See [`PROJECT_REPORT.md`](PROJECT_REPORT.md) §15.

## Limitations

See [`PROJECT_REPORT.md`](PROJECT_REPORT.md) §14.

## Research Contribution

See [`PROJECT_REPORT.md`](PROJECT_REPORT.md) §16.

## License

Provided as-is for academic use. Add a license of your choice
(e.g. MIT) if you plan to publish this publicly.
