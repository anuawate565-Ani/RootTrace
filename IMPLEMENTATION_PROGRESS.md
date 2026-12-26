# RootTrace End-to-End Transformation & Remediation Progress

**Updated:** 2026-12-26
**Baseline commit:** `e48663c` (`main`, uncommitted platform + remediation changes)
**Stack:** React 19 + TypeScript + Vite + Tailwind CSS v4 + Three.js | FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic (PostgreSQL-ready, local SQLite default)

## Phase Checklist

- [x] **Phase 0 â€” Project Discovery & Technical Foundation**: Inspected repo, dependencies, Docker, existing MVP routes, diagnosis engine, content JSON, and tests.
- [x] **Phase 1 â€” Product Architecture & Database**: SQLAlchemy 2.0 models (`26` tables total), initial migration `cbd677cbccb5_initial_platform_schema.py` (`24` tables) + incremental migration `c93ddbdc31ba_add_teacher_invites_rate_limit_buckets_.py` (`teacher_invites`, `rate_limit_buckets`, `pending`/`declined` membership statuses), `scrypt` password hashing, revocable HMAC-SHA256 sessions + `rt_csrf` double-submit CSRF cookie, RBAC + ownership guards.
- [x] **Phase 2 â€” Improved Core Diagnosis Engine**: Modular `backend/app/engine/multi_diagnosis.py` preserving legacy `D01`â€“`D06` pipeline; cross-clause meta-negation + whitespace-clause fix (`clauses.py`/`negation.py`), `PCT-7-01`/`GEO-5-02`/`DAT-5-02` false-positive guards, zero-width/whitespace safety normalization, PII redaction.
- [x] **Phase 3 â€” Expanded Question Bank (Classes 5â€“8)**: `content/catalog/catalog.json` + legacy `content/*.json` seeded into DB: `26` draft topics, `25` draft concepts, `19` draft prerequisite edges (`0` approved), `22` draft misconception patterns, `22` draft exercises, `55` draft questions (`D01`â€“`D06` + `49` catalog).
- [x] **Phase 4 â€” Interactive 3D & 2D Math Visualization Engine**: Lazy-loaded Three.js (`vendor-three` split) + on-demand rendering (`ThreeStage.tsx` reduced-motion fix) + 2D SVG fallbacks; fixed `DecimalsVisualizer` duplicate key and `GeometryVisualizer` pyramid fallback label.
- [x] **Phase 5â€“7 â€” Student, Teacher & Admin Portals**: Consent-gated email invitations + student accept/decline/join-by-code, deduplicated `exercises_completed` across all endpoints (`AUDIT-009`), Admin API (`/api/v1/admin/*`) & Admin Console tab (single-use hashed teacher invites, user status toggle with session revocation, catalogue review summary), `try/catch` error handling across all dashboard mutations.
- [x] **Phase 8 â€” Concept Map & Review Workflow**: Empty state, Retry button, keyboard `Space` `preventDefault()`, two distinct authenticated user IDs + required rationale (`>= 8` chars), `ConceptMapPage.test.tsx`.
- [x] **Phase 9â€“11 â€” Optional Verifier, i18n/Voice & UI**: Gemini disabled by default (`LLM_ENABLED=false`), transparent Hindi/Marathi Devanagari voice capture notices keeping draft text in editor, EN/HI/MR UI labels, responsive dark design system.
- [x] **Phase 12 â€” Security, Supply-Chain & Docker Remediation**: Closed teacher self-reg (`teacher_invite_required`), CSRF middleware + client headers, `DatabaseRateLimiter` (`rate_limit_buckets`), `Cache-Control: no-store` on `/api/`, `.dockerignore`/`.vercelignore` fixes (`docs/*` + `!docs/REVIEWS/`, `data/` excluded), non-root `appuser` + `HEALTHCHECK` Dockerfile, `vitest@4.1.12` + `jsdom@31.3.0` (`npm audit`: `0 vulnerabilities`).
- [x] **Phase 13 â€” Full Verification & Independent Audit**: Ruff (`78` files) + Mypy strict (`55` files) + Pytest (`96 passed, 1 deselected`) + `scripts/check_claims.py` + ESLint + TypeScript + Vitest (`25 passed`, `9` files) + Vite build (`index` `142.77 kB`) + Playwright `npm run test:e2e` (`16 passed`, `E1`â€“`E10`, `P1`â€“`P6`, Axe clean) + Alembic round-trip (`5/5` `RC=0`) + PostgreSQL static DDL (`26/26`) + static security scan (`[]`) + prior unchanged live Docker build & smoke test (`200`, `uid=100(appuser)`).
- [x] **Phase 14 â€” Manual Bug Remediation, Concept Map Accessibility & Reports**: Fixed `CatalogQuestionPage` student explanation display + reload retrieval (`GET /api/v1/catalog/questions/{code}/latest-attempt`), fixed `INT-6-01` `INT-M01`/`INT-M02` cues + `reasoning_not_validated` notice, proved Teacher Review repeated rows are genuine distinct submissions and added `attempt_id`/timestamp + optional latest-only filter, hardened Voice API error mapping/lifecycle, fixed Student History `safety_stop` badge & Journal labels, added Concept Map `"List view (accessible)"` toggle, and updated `README.md`, `AUDIT_FINDINGS.md`, `TEST_RESULTS.md`, `FINAL_AUDIT_REPORT.md`, `SECURITY_REVIEW.md`, and `IMPLEMENTATION_PROGRESS.md`.

## Remaining External Dependencies

- Live PostgreSQL runtime verification (only static DDL compilation tested locally).
- Hosted Vercel deployment & environment variable configuration (`DATABASE_URL`, `AUTH_SECRET_KEY`, `APP_ENV`, `LLM_ENABLED=false`).
- Human safeguarding review of `content/safety/terms.json` and educator approval of `draft` curriculum items/edges.
- Real-school verifiable parental consent / DPDP legal review before onboarding real minor students.
