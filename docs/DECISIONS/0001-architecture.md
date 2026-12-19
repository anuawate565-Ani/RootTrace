# ADR-0001: Single-Origin Stateless Application Architecture

**Status:** Accepted  
**Date:** 2026-12-19

## Context

RootTrace is a stateless fraction misconception diagnostic MVP for Classes 5–8. The specification (Section 3) requires minimal operational complexity, single-origin delivery, and zero database or multi-service infrastructure.

## Decision

1. **Single Service & Single Origin:** One FastAPI application serves both `/api/v1/*` JSON endpoints and the built React/Vite static frontend (`frontend/dist`) from the same origin. No CORS configuration is used.
2. **Backend Stack:** Python 3.12 (in container), FastAPI, Pydantic v2, and `pydantic-settings`. `httpx` is included only for the optional Gemini verifier.
3. **Frontend Stack:** React, TypeScript (`strict` mode), Vite, Tailwind CSS, and React Router. CSS transitions only (no Next.js, no Framer Motion).
4. **Content Storage:** Versioned JSON files under `/content`, validated at startup and reviewed like code. No database, ORM, migrations, Redis, or embeddings are used.
5. **Packaging & Hosting:** One `Dockerfile` targeting Hugging Face Spaces (Docker SDK). Port, sleep, and environment rules will be verified against current Hugging Face Spaces documentation before writing `docs/RUNBOOK.md`.
6. **Routing Boundary:** Non-API `GET` requests return the SPA entry HTML (`index.html`), while unknown `/api/*` paths return the standard JSON error envelope (`not_found`).

## Consequences

- Deployment is a single container with no external database or cache dependencies.
- All API and static routing stays on one origin, eliminating CORS complexity and third-party asset requests.
- Multi-instance deployments require an external shared rate limiter (documented in `docs/RUNBOOK.md`).
