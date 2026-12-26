# RootTrace â€” Final Verification & Test Results

**Verification Date:** 2026-12-26
**Environment:** Windows PowerShell 5.1 Â· Python `3.13.14` (`.venv`) Â· Node `26.15.0` Â· Docker `29.10.2` (daemon running) Â· Headless Chromium (Playwright)
**AI Verifier Mode:** `LLM_ENABLED=false` (`.env` untouched, confirmed gitignored via `.gitignore:14:.env`).
**Note:** Every result below comes directly from the final post-remediation run against the current working tree.

---

## Summary Table

| Test Category | Command | Result | Evidence / Exact Output |
| --- | --- | --- | --- |
| Ruff format check | `.\.venv\Scripts\ruff format --check backend api` | **PASS** | `78 files already formatted` |
| Ruff lint | `.\.venv\Scripts\ruff check backend api` | **PASS** | `All checks passed!` |
| Mypy strict | `.\.venv\Scripts\mypy --config-file backend/pyproject.toml backend/app api` | **PASS** | `Success: no issues found in 55 source files` |
| Pytest (backend + integration + adversarial) | `.\.venv\Scripts\pytest -c backend/pyproject.toml backend/tests -m "not live" -q` | **PASS** | `96 passed, 1 deselected, 1 warning in 69.29s` *(Starlette `httpx`/`httpx2` warning; live Gemini test deselected)* |
| Claims check | `.\.venv\Scripts\python scripts/check_claims.py` | **PASS** | `Claims check passed.` |
| ESLint | `npm --prefix frontend run lint` | **PASS** | Exit `0`, zero warnings/errors |
| TypeScript check | `npm --prefix frontend run typecheck` | **PASS** | Exit `0`, zero errors |
| Vitest unit & component tests | `npm --prefix frontend run test` | **PASS** | `Test Files 9 passed (9)`, `Tests 25 passed (25)` in `8.43s` *(zero `act(...)` warnings)* |
| Production build | `npm --prefix frontend run build` | **PASS** | Built in `3.81s`; `index` `142.77 kB`, `vendor-react` `263.17 kB`, `ThreeStage` `3.88 kB`, `vendor-three` `566.12 kB` (gzip `142.70 kB`, lazy-loaded on `/visuals`) |
| npm dependency audit | `npm --prefix frontend audit` | **PASS** | `found 0 vulnerabilities` *(down from 5: 1 moderate, 2 high, 2 critical)* |
| Playwright E2E + Axe (single combined run) | `npm run test:e2e` (against fresh `frontend/dist`, isolated temp DB server on `127.0.0.1:8010`) | **PASS** | `16 passed (18.7s)` â€” `E1`â€“`E10`, `P1`â€“`P6`, zero serious/critical Axe violations |
| Alembic migrations round-trip | `alembic -c backend/alembic.ini upgrade head / downgrade -1 / upgrade head / downgrade base / upgrade head` | **PASS** | All `5` commands exited `RC=0` across `cbd677cbccb5` and `c93ddbdc31ba` |
| PostgreSQL DDL compilation | SQLAlchemy `CreateTable(t).compile(dialect=postgresql.dialect())` | **PASS** | `PG_TABLES: 26`, `PG_DDL_ERRORS: []` |
| Docker build & live smoke test | Prior pass (Dockerfile / `.dockerignore` unchanged since) | **PASS** | Health `200`, `uid=100(appuser) gid=101(appgroup)`, `SPA_STATUS=200`; container & image removed cleanly |
| Static security pattern scan | Python regex scan over `backend/app`, `frontend/src`, `api` | **PASS** | `STATIC_SEC_HITS: []` â€” zero `eval`/`exec`, raw SQL f-strings, `dangerouslySetInnerHTML`, `shell=True`, `pickle.load`, or `yaml.load` |

---

## Verified Seeded Database Counts (Temp SQLite DB vs Local `data/roottrace.db`)

- `topics`: `26` (all `draft_awaiting_review`)
- `concepts`: `25` (all `draft`)
- `edges`: `19` (`edge_statuses: ['draft']`, **`0` approved**)
- `misconceptions`: `22` (all `draft`)
- `exercises`: `22` (all `draft`)
- `questions`: **`55`** on fresh seed (`D01`â€“`D06` legacy + `49` catalog items; all `draft`); **`56`** in local `data/roottrace.db` (includes teacher-generated draft `TCH-6-6884`: `"Which fraction is equal to 1/2?"`, untouched)
- `users`: `4` synthetic demo accounts (`student`, `arjun`, `teacher`, `admin`)
- Local `data/roottrace.db` read-only check (`430080` bytes): `student_attempts=25`, `diagnosis_results=25`, `evidence_records=4`, `exercise_attempts=1`, `teacher_feedback=2`, `teacher_invites=0`, `rate_limit_buckets=8`, `INT-6-01` attempts = `19` (`19` distinct IDs: `4, 8, 9, 10, 11â€“24, 25`)
- ORM tables / PostgreSQL DDL tables: `26` (includes `teacher_invites` and `rate_limit_buckets`)

---

## Verified Diagnosis & Security Regression Coverage

- **`AUDIT-032` / `AUDIT-033` / `AUDIT-034` / `AUDIT-035` (`test_int_6_01_reasoning_latest_attempt_and_admin_rbac`, `CatalogQuestionPage.test.tsx`, `VoiceAndI18n.test.ts`, Playwright `P6`):**
  - `INT-6-01` Case A (`A`, `"I ignored the negative sign and treated -3 as positive 3. Then I added 3 and 5."`) -> `is_correct: True`, `outcome: "correct_with_conflicting_reasoning"`, `findings: ['INT-M01']`, quote `"ignored the negative sign"`, `explanation.text != solution_explanation`.
  - `INT-6-01` Case B (`B`, `"I added 3 and 5 to get 8, then kept the negative sign from -3."`) -> `is_correct: False`, `outcome: "evidence_supported_finding"`, `findings: ['INT-M02']`, `strength: "choice_and_explanation"`.
  - `INT-6-01` Case C (`A`, `"I got 2 because I added 3 and 5, then subtracted 6."`) -> `is_correct: True`, `outcome: "correct"`, `findings: []`, `notices: ['reasoning_not_validated']` (no `INT-M02` false positive).
  - `INT-6-01` Case D (`A`, `"I start at -3 and move 5 steps to the right on the number line, so I reach 2."`) -> `outcome: "correct"`, `findings: []`, no `reasoning_not_validated` notice.
  - `GET /api/v1/catalog/questions/INT-6-01/latest-attempt` returns Case C on reload, omits text on `safety_stop`, returns `401` when anonymous (`client.cookies.clear()`), and `403` for teachers.
  - Admin RBAC enforced across `GET /api/v1/admin/overview`, `/users`, `/teacher-invites`, `/catalog-summary` (`401` anon, `403` student/teacher, `200` admin) and `PATCH /api/v1/admin/users/1` (`403` teacher).
  - Repeated identical submissions create distinct `attempt_id` values in `/api/v1/teacher/reviews`; whitespace-only explanation records `status: "not_provided"`.
  - Catalog `expected_reasoning` false-positive check across all `55` fresh-seeded items returned `EXPECTED_REASONING_FALSE_POSITIVES: []`.

- **`AUDIT-012` false positives & negation (all passing in `test_audit_012_false_positives_negation_and_safety_normalization`):**
  - `PCT-7-01`: `"25% means 25 out of 100, so 25% of 80 is 20."` -> `correct`, `findings: []` (true positive `"25% means 25 apples."` -> `['PCT-M01']`).
  - `GEO-5-02`: `"Area is length x width, but perimeter is 2 x (5 + 3) = 16."` -> `correct`, `findings: []` (true positive `"For perimeter I multiplied length x width."` -> `['GEO-M01']`).
  - `DAT-5-02`: `"I counted 3 stars and multiplied by 2 to get 6."` -> `findings: []`.
  - `D01` cross-clause meta-negation: `"That idea is wrong, because 8 is greater than 4."`, `"I thought 8 is greater than 4, but that is wrong."`, `"No, that is false: 8 is greater than 4."` -> `findings: []`, `not_confirmed: [{'misconception_id': 'M01', 'reason': 'negated'}]` (both catalog and legacy `/api/v1/diagnoses`).
  - Positive control (`"1/8 is greater because 8 is greater than 4."`) and separate sentence (`"My first guess was wrong. 8 is greater than 4."`) -> `['M01']`.
  - Safety normalization: `"fixture\u200b_unsafe_word"` -> `safety_stop`, `is_correct: None`.
- **`AUDIT-015` / `AUDIT-026`:** Blocked public teacher self-reg (`403`), blocked admin reg (`422`), admin-issued SHA-256 invite single-use & email-hint checks, consent-gated pending enrollment (`403` before accept, `200` after), admin self-deactivation block (`422`), deactivation session revocation (`401`).
- **`AUDIT-020`:** Rejected `Origin: https://evil.example`, `Origin: null`, missing `X-CSRF-Token`, mismatched `X-CSRF-Token` (`403`); valid token accepted (`201`).
- **`AUDIT-014`:** Shared `DatabaseRateLimiter` across two separate `create_app()` instances shares count accurately; per-account login throttling does not block a second student account on the same IP.
- **`AUDIT-009`:** Solving `E01` 3 times keeps `exercises_completed == 1` across `/student/progress`, `/student/dashboard`, and `/teacher/classes/{id}/students`, while preserving all `>= 3` `ExerciseAttempt` rows in `/student/history`.
- **`AUDIT-008`:** All `200` seeds across `equivalent_fraction`, `percent_of`, `linear_equation`, and `cuboid_volume` produce strictly unique option labels.

---

## Checks Not Verifiable Locally

- **Live PostgreSQL runtime** (`psql` is not installed; no PostgreSQL server attached locally).
- **Live Vercel deployment** (no deployment performed per scope rules).
- **Live Gemini API verification** (`LLM_ENABLED=false`, `-m "live"` deselected).
- **Physical microphone capture & Safari/Firefox browser engines** (Playwright ran headless Chromium only).
- **Human safeguarding / educator validation** of `content/safety/terms.json` and `draft` curriculum items/edges.
