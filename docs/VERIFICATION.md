# RootTrace — Verification Record

## Verified External References

- **Gemini REST API** (checked 2026-12-19 via `ai.google.dev` documentation):
  - Endpoint: `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`
  - Auth header: `x-goog-api-key`
  - JSON output: `generationConfig.responseMimeType = "application/json"`
  - Model ID: `gemini-2.5-flash`

## Executed Commands & Results

- **Backend Lint**: `.\.venv\Scripts\ruff check backend` → exit `0` (`All checks passed!`)
- **Backend Format**: `.\.venv\Scripts\ruff format --check backend` → exit `0`
- **Backend Typecheck**: `.\.venv\Scripts\mypy --config-file backend/pyproject.toml backend/app` → exit `0` (`Success: no issues found in 39 source files`)
- **Backend Tests (non-live)**: `.\.venv\Scripts\pytest -c backend/pyproject.toml backend/tests -m "not live" -q` → exit `0` (`72 passed` after post-M10 audit fixes)
- **Backend Live Tests**: `.\.venv\Scripts\pytest -c backend/pyproject.toml backend/tests/live -m live -q` → exit `0` (`1 skipped` — `GEMINI_API_KEY` not set)
- **Frontend Lint**: `npm --prefix frontend run lint` → exit `0`
- **Frontend Typecheck**: `npm --prefix frontend run typecheck` → exit `0`
- **Frontend Unit Tests**: `npm --prefix frontend run test` → exit `0` (`3 passed (3)`, `9 passed (9)`)
- **Frontend Build**: `npm --prefix frontend run build` → exit `0`
- **Playwright E2E + Axe**: `npx playwright test --config=playwright.config.ts` → `8 passed` (`E1`–`E8` including `D01`–`D06` end-to-end, mobile overflow check, and 0 serious/critical axe violations)
- **Claims Check**: `.\.venv\Scripts\python scripts/check_claims.py` → exit `0` (`Claims check passed.`)
- **Status Script**: `.\.venv\Scripts\python scripts/status.py` → exit `0` (`accuracy: not measured`)

## Not Verified / Blocked

- `docker build -t roottrace .` / `docker run -p 7860:7860 roottrace` / `bash scripts/smoke.sh http://localhost:7860`: Not run locally because Docker Desktop is not installed on this machine.
- Public Hugging Face Spaces deployment URL: Not deployed (no HF account/secrets provisioned).
