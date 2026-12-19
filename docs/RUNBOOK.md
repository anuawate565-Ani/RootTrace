# RootTrace — Operations & Deployment Runbook

## Environment Variables

| Variable | Default | Source / Purpose |
|---|---|---|
| `APP_ENV` | `development` | `development`, `demo`, or `production`. `production` refuses `LLM_ALLOW_REAL_STUDENT_DATA=true`. |
| `LOG_LEVEL` | `INFO` | Python logging level (`INFO`, `WARNING`, etc.). |
| `LLM_ENABLED` | `false` | Enables optional Gemini verifier when `true`. |
| `LLM_ALLOW_REAL_STUDENT_DATA` | `false` | Allows non-demo text to reach verifier only if `APP_ENV != production` and `docs/PRIVACY.md` records verified terms. |
| `LLM_TIMEOUT_S` | `8` | HTTP timeout in seconds for Gemini REST call. |
| `GEMINI_MODEL` | `""` | Verified Gemini model ID (e.g. `gemini-2.5-flash`) when `LLM_ENABLED=true`. |
| `GEMINI_API_KEY` | `None` | Server-only secret environment variable; never exposed to frontend. |

## Rate Limiting & Multi-Instance Note

- In-memory per-IP rate limits: 20 diagnoses/min and 60 exercise attempts/min, plus a 4 KB request body limit.
- A multi-instance deployment requires an external shared rate limiter.

## Hugging Face Spaces (Docker SDK)

- `README.md` sets `sdk: docker` and `app_port: 7860`, matching `EXPOSE 7860` and `uvicorn ... --port 7860` in `Dockerfile`.
- Note: Docker Desktop is not installed on the local development machine; container build/run and `scripts/smoke.sh` must be executed in an environment with Docker available.
