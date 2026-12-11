# tests/

Backend unit/integration tests live in `backend/tests/` (run via
`pytest` from the `backend/` directory). This top-level `tests/` folder
is reserved for cross-cutting or end-to-end tests that span both the
frontend and backend (e.g. Playwright/Cypress flows), which are not
included in this iteration of the project.
