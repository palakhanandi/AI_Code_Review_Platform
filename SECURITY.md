# SECURITY.md

This document explains the security design of the AI Code Review & Bug
Prediction Platform and what a reviewer/examiner should check.

## 1. Secrets management

- All secrets (`GITHUB_CLIENT_SECRET`, `GEMINI_API_KEY`, `JWT_SECRET`,
  database credentials) are read exclusively from environment variables
  via `backend/app/config.py` (Pydantic `BaseSettings`). None are
  hard-coded anywhere in the codebase.
- `.env.example` documents every required variable with empty
  placeholders. The real `.env` file is excluded from version control via
  `.gitignore`.
- GitHub's OAuth access token for each user is stored server-side in the
  `users.github_access_token` database column and is **never** sent to
  the frontend. All GitHub API calls are proxied through backend
  endpoints that attach the token server-side.

## 2. Authentication & authorization

- Users authenticate exclusively via **GitHub OAuth** (the "web
  application flow"). The platform never asks for or stores GitHub
  passwords.
- The OAuth flow uses a random, single-use `state` parameter
  (`app/utils/security.py::generate_oauth_state`) to prevent CSRF
  against the callback endpoint.
- After GitHub login, the backend issues its own short-lived JWT
  (`app/utils/security.py::create_access_token`), used to authenticate
  subsequent API calls via the `Authorization: Bearer <token>` header.
  The JWT is validated on every protected request
  (`app/routers/deps.py::get_current_user`).
- Every review/history/report endpoint scopes queries to
  `ReviewSession.user_id == current_user.id`, so one user cannot read or
  download another user's review data by guessing an ID.

## 3. OAuth scope minimization

- The GitHub OAuth scope requested is `read:user repo` (see
  `GITHUB_OAUTH_SCOPE` in `config.py`) — enough to read repository and
  pull-request data, without requesting scopes like `delete_repo` or
  `admin:org` that the platform never uses.

## 4. Input validation

- All request bodies are validated via Pydantic schemas
  (`app/schemas/`) before reaching business logic.
- Gemini's response is treated as untrusted input: `review_service.py`
  strictly validates the JSON shape, whitelists `category`/`severity`
  values, and truncates free-text fields before they are ever stored or
  rendered, mitigating prompt-injection-adjacent risks (e.g. Gemini
  being tricked into returning oversized or malformed content via a
  crafted diff).

## 5. No arbitrary code execution

- The platform **never executes** any code submitted via a pull
  request. CodeBERT inference is a forward pass through a
  classification model (not code execution); Gemini only *reads* diffs
  as text. There is no `eval`, `exec`, or sandboxed-execution component
  anywhere in the review pipeline.

## 6. CORS

- `CORSMiddleware` in `app/main.py` restricts allowed origins to
  `CORS_ORIGINS` (defaults to the local frontend dev server). Update
  this to your deployed frontend's origin in production — do not use
  `allow_origins=["*"]` alongside credentialed requests in production.

## 7. Rate limiting

- `slowapi` enforces a default rate limit (`RATE_LIMIT_DEFAULT`, default
  `60/minute`) per client IP across the API, mitigating abuse of the
  (costly) Gemini/CodeBERT review endpoint.
- GitHub's own API rate limits are surfaced to the user as a clear
  `429` (`GitHubRateLimitError`) rather than a generic failure.

## 8. Error handling

- Global exception handlers in `app/main.py` ensure:
  - known errors (`HTTPException` subclasses in `app/utils/errors.py`)
    return a safe, user-friendly `{"detail": "..."}` message.
  - any unhandled exception returns a generic `500` message to the
    client, while the full traceback is logged server-side only —
    internal details (stack traces, DB connection strings, etc.) are
    never leaked to the frontend.

## 9. Dependency & data hygiene

- `.gitignore` excludes `.env` files, local SQLite databases, generated
  PDF reports, and large trained-model binaries (`*.bin`,
  `*.safetensors`) from version control.
- Demo/seed data, if used, must be clearly labelled `demo` and must
  never be presented as real review results (see `PROJECT_REPORT.md`
  for the academic-integrity policy this enforces).

## 10. Known limitations (documented, not hidden)

- The in-memory OAuth `state` store (`app/routers/auth.py`) is
  per-process; a multi-instance production deployment should replace it
  with a shared store (Redis) or a signed, http-only cookie.
- JWTs are not currently revocable before expiry (no server-side
  blocklist). For a production system, add a token-revocation list or
  shorten `JWT_EXPIRE_MINUTES` and add refresh tokens.
- The PDF report generator and CodeBERT/Gemini calls run synchronously
  within the request; a production deployment should move long-running
  reviews to a background task queue (e.g. Celery/RQ) to avoid tying up
  a web worker.
