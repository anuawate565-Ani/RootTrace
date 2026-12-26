# RootTrace â€” Adversarial Audit Findings Ledger

**Updated:** 2026-12-26 (Post-Remediation & Independent Audit Pass)
**Branch / Base Commit:** `main`, base `e48663c` + uncommitted platform & remediation changes
**Claims Policy:** No unsupported claims about diagnostic accuracy, learning outcomes, or educator approvals. All educational content remains `draft` (`0` approved prerequisite edges).

---

## Status Summary

| ID | Severity | Component | Status | Summary |
| --- | --- | --- | --- | --- |
| `AUDIT-001` | **Critical** | Alembic Migrations | **FIXED** | Replaced empty initial migration with `cbd677cbccb5` (`24` tables) + added incremental `c93ddbdc31ba` (`26` tables total). |
| `AUDIT-002` | **High** | Concept Edge Review | **FIXED** | Dual approval binds two distinct authenticated `user.id` FKs (`reviewer_1_user_id != reviewer_2_user_id`). |
| `AUDIT-003` | **High** | CSV Exports | **FIXED** | `_csv_safe()` neutralizes `=`, `+`, `-`, `@`, `\t`, `\r` formula prefixes in student & teacher CSVs. |
| `AUDIT-004` | **High** | Teacher Validation | **FIXED** | Strict `DraftOptionIn` schema + `evidence_record_id` linkage check return `422` instead of `500`. |
| `AUDIT-005` | **High** | Production Config | **FIXED** | `create_app()` rejects `APP_ENV=production` when `AUTH_SECRET_KEY` has `< 16` chars. |
| `AUDIT-006` | **High** | Authorization / IDOR | **FIXED** | Cross-class `assignment_id` and cross-student `diagnosis_result_id` blocked with `403`. |
| `AUDIT-007` | **High** | Rate Limiting | **FIXED** | Auth, register, diagnosis, and exercise endpoints enforced via shared `DatabaseRateLimiter`. |
| `AUDIT-008` | **High** | Question Generator | **FIXED** | Distractor collisions fixed in `percent_of`, `cuboid_volume`, and `linear_equation` (`200/200` seeds unique). |
| `AUDIT-009` | **Medium** | Exercise Aggregation | **FIXED** | Empty MCQ returns `422`; `exercises_completed` deduplicated by distinct `exercise_id` in `/student/progress`, `/student/dashboard`, `/teacher/classes/{id}/students`, and badge awards. |
| `AUDIT-010` | **Medium** | Assignments API | **FIXED** | Unknown `question_codes` rejected with `422`. |
| `AUDIT-011` | **Medium** | HTTP Headers | **FIXED** | Added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, and `Cache-Control: no-store` on `/api/`. |
| `AUDIT-012` | **Medium** | Diagnosis Engine / Negation | **FIXED** | Fixed `PCT-7-01`, `GEO-5-02`, `DAT-5-02` false positives + cross-clause meta-negation (and whitespace clause bug); content remains `draft` for educator review. |
| `AUDIT-013` | **Low** | Docs / Warnings / Chunks | **FIXED** | Reconciled `README.md`, `IMPLEMENTATION_PROGRESS.md`, eliminated `App.test.tsx` `act(...)` warnings, and split `vendor-react` / `vendor-three` chunks. |
| `AUDIT-014` | **Medium** | Rate Limiting (NAT/Shared) | **FIXED** | Added `DatabaseRateLimiter` (`rate_limit_buckets` table) + per-user / per-account keying; E2E suite passes `16/16` in one run. |
| `AUDIT-015` | **High** | Auth / Privacy / Consent | **FIXED** | Closed public teacher self-registration (admin-issued single-use hashed invites required); unilateral email enroll changed to `pending` consent-gated invitation; admin registration blocked. |
| `AUDIT-016` | **Medium** | Voice / Localization | **OPEN** *(UI/fallback FIXED)* | Transparent Hindi/Marathi notice warns Devanagari stays in the editor and diagnosis is English-only; text is preserved in editor on `not_analysed_language`. Full translated curriculum diagnosis remains pending educator translations. |
| `AUDIT-017` | **Low** | Safety Terms & Drafts | **OPEN** *(External Review)* | Added zero-width/whitespace normalization in `safety.py`. `content/safety/terms.json` remains placeholder (`terms: []`) and all content/edges remain `draft` pending human safeguarding/educator review. |
| `AUDIT-018` | **Low** | Edge Review Metadata | **FIXED** | Approve/reject requires rationale (`>= 8` chars); authenticated `user.display_name` used; rejecting user ID recorded. |
| `AUDIT-019` | **Low** | Dual Route Docs | **VERIFIED** | `README.md` documents legacy stateless `/api/v1/diagnoses` vs DB-backed `/api/v1/catalog/*`. |
| `AUDIT-020` | **High** | CSRF & E2E Script | **FIXED** | Implemented `Origin`/`Referer` + double-submit `rt_csrf`/`X-CSRF-Token` middleware, client header wiring (`platformApi.ts` & `api.ts`), and added `test:e2e` scripts in `frontend/package.json` and root `package.json`. |
| `AUDIT-021` | **Critical** | Docker Build (`.dockerignore`) | **FIXED** | `.dockerignore` excluded `docs/`, breaking `COPY docs/REVIEWS /app/docs/REVIEWS`. Fixed to `docs/*` + `!docs/REVIEWS/`, added `alembic.ini`/`alembic/`, non-root `appuser`, `HEALTHCHECK`. Live build & smoke test passed. |
| `AUDIT-022` | **High** | Packaging Privacy (`.dockerignore`/`.vercelignore`) | **FIXED** | `data/` was not excluded from Docker/Vercel build contexts (risk of bundling local SQLite DB). Excluded `data/` and `test-results/` in both ignore files. |
| `AUDIT-023` | **High** | Supply Chain (`npm audit`) | **FIXED** | Upgraded `vitest` (`4.1.12`, removing `tinypool`) and `jsdom` (`31.3.0`, `parse5@8.1.1`). `npm audit` now reports **`0 vulnerabilities`**. |
| `AUDIT-024` | **Medium** | Visualizers (`ThreeStage.tsx`) | **FIXED** | `zoom()`/`resetView()` did not trigger a redraw under `prefers-reduced-motion: reduce`, and continuous idle `rAF` burned CPU. Switched to on-demand rendering via `renderRef.current?.()`. |
| `AUDIT-025` | **Low** | Visualizers (`Decimals` / `Geometry`) | **FIXED** | Fixed duplicate React key (`key={item.label}`) when Decimal A == B in `DecimalsVisualizer.tsx` and pyramid 2D fallback label in `GeometryVisualizer.tsx`. |
| `AUDIT-026` | **Medium** | Missing Admin API & Console | **FIXED** | Added RBAC-gated `/api/v1/admin/*` router (overview, users, status toggle with session revocation, teacher invites, catalog summary) + Admin Console tab in `TeacherDashboardPage.tsx` + `P5` E2E + explicit `401`/`403`/`200` backend RBAC assertions. |
| `AUDIT-027` | **Medium** | Clause Splitter Bug | **FIXED** | `clauses.py` emitted whitespace-only clauses (`" "`) between `,` and `because`, breaking cross-clause meta-negation lookup. Fixed to skip whitespace-only segments. |
| `AUDIT-028` | **Low** | ConceptMap UX & Tests | **FIXED** | Added empty state, Retry button on error, `Space` `preventDefault()`, rationale validation, accessible non-SVG `"List view (accessible)"` toggle, and `ConceptMapPage.test.tsx`. |
| `AUDIT-029` | **Medium** | Vercel DB Env Requirement | **OPEN** | Default `DATABASE_URL=sqlite:///./data/roottrace.db` targets a read-only path on Vercel unless overridden with PostgreSQL or `sqlite:////tmp/roottrace.db`. Documented in `README.md` and `FINAL_AUDIT_REPORT.md`. |
| `AUDIT-030` | **Low** | Error Handling / Decline Re-invite | **OPEN** | Teachers can re-invite a student whose invitation status is `declined` (resets to `pending` without exposing data). Intentional product-policy decision pending institutional cooldown specification. |
| `AUDIT-031` | **Low** | Unverifiable Environments | **NOT VERIFIED** | Live PostgreSQL runtime, Vercel hosted deployment, live Gemini API, physical microphone capture, and Safari/Firefox rendering cannot be executed in this local environment. |
| `AUDIT-032` | **High** | Explanation Display (`CatalogQuestionPage.tsx`) | **FIXED** | Student page previously rendered `solution_explanation` under label `"Explanation:"` without displaying `result.explanation.text`. Separated **Your submitted explanation** (with highlights / `"No written explanation was provided."` / `"Not analysed (language)"`) from **Suggested solution** / **Expected reasoning**, added reload persistence via `GET /api/v1/catalog/questions/{code}/latest-attempt`, stale-result clearing, and `safety_stop` textarea clearing. |
| `AUDIT-033` | **High** | Integer Diagnosis (`INT-6-01`) | **FIXED** | Same-topic pattern scanning, tense-aware `INT-M01`/`INT-M02` cues, `INT-M02` negative-sign-retention guard (prevents false positive on `"added 3 and 5, then subtracted 6"`), number-line right/left move recognition, and honest `reasoning_not_validated` notice when answer is correct without validated reasoning. |
| `AUDIT-034` | **Medium** | Teacher Review Repeated Rows | **FIXED** | Read-only SQLite audit proved all `19` `INT-6-01` rows in `data/roottrace.db` (including `14` identical Case C entries, `attempt_id` `11`â€“`24`) are **genuine separate submissions**, not SQL join duplicates. Added `attempt_id`, `selected_option_key`, `created_at` to `/api/v1/teacher/reviews` + optional **"Latest attempt per student & question only"** checkbox (default `false`; full history preserved). |
| `AUDIT-035` | **Medium** | Voice Capture Error Handling (`voice.ts`) | **FIXED** | Added `isVoiceSecureContext()`, comprehensive Web Speech API error mapping (`network`, `not-allowed`, `service-not-allowed`, `audio-capture`, `no-speech`, `aborted`, `language-not-supported`), `try/catch` around `start()`, duplicate-session guard, and unmount cleanup. Real Chromium speech servers remain external (`network` error expected offline/headless). |
| `AUDIT-036` | **Low** | Student History `safety_stop` & Journal Labels | **FIXED** | Fixed History badge showing `"Not quite"` for `safety_stop` (now `"Support shown"`), and explicitly separated `"Your submitted explanation:"` vs `"No written explanation was provided."` and `"Suggested solution:"` in Mistake Journal. |

---

## Key Newly Verified Root Causes & Evidence (2026-12-26)

1. **`AUDIT-021` (`.dockerignore` broke Docker build):**
   - *Repro:* `docker build -t roottrace:audit-check .` failed at line 20: `ERROR: "/docs/REVIEWS": not found (excluded by .dockerignore)`.
   - *Fix:* `.dockerignore` changed from `docs/` to `docs/*` + `!docs/REVIEWS/`, excluding `data/` and `test-results/`. `Dockerfile` updated to copy `backend/alembic.ini` + `backend/alembic`, run as non-root `appuser` (`uid=100`), and define `HEALTHCHECK`.
   - *Verification:* Clean build + live container health check returned HTTP `200`, `CONTAINER_USER: uid=100(appuser)`, `SPA_STATUS=200`.

2. **`AUDIT-027` (`clauses.py` whitespace-only clause bug):**
   - *Repro:* `"That idea is wrong, because 8 is greater than 4."` split into `["That idea is wrong", " ", " 8 is greater than 4"]`, so `clauses[idx - 1]` was `" "`, causing cross-clause meta-negation to fail.
   - *Fix:* Skipped whitespace-only segments in `backend/app/engine/clauses.py`.
   - *Verification:* `test_audit_012_false_positives_negation_and_safety_normalization` verifies all 3 meta-negation phrasings suppress `M01`, while positive controls and separate sentences remain detected.

3. **`AUDIT-015` (Teacher self-registration & unilateral enrollment):**
   - *Repro:* Previously `POST /api/v1/auth/register` accepted `role="teacher"` freely and `POST /api/v1/teacher/classes/{id}/students` set `status="active"` immediately.
   - *Fix:* Added `teacher_invites` table (SHA-256 `code_hash`), admin invite endpoints, `pending` invitation status in `class_memberships`, and student accept/decline endpoints + UI.
   - *Verification:* `test_auth_rbac_and_teacher_class_isolation` and `test_consent_gated_enrollment_and_admin_controls` verify `403` without/wrong/reused invite, `422` for `role="admin"`, `403` on pending student records, and `200` after student acceptance.

4. **`AUDIT-020` (CSRF protection & stateless MVP compatibility):**
   - *Repro:* State-changing cookie routes lacked CSRF checks; during testing, a logged-in student hitting stateless `POST /api/v1/diagnoses` triggered `403 csrf_token_invalid`.
   - *Fix:* Added `Origin`/`Referer` + double-submit `rt_csrf`/`X-CSRF-Token` middleware in `backend/app/main.py` (exempting stateless `/api/v1/diagnoses` & `/api/v1/exercises/*` from double-submit while keeping `Origin` checks), wired `X-CSRF-Token` in `platformApi.ts` and `api.ts`.
   - *Verification:* `test_csrf_protection_and_shared_db_rate_limiter` verifies `403` on `Origin: https://evil.example`, `Origin: null`, missing token, and wrong token, and `201` on matching token.

6. **`AUDIT-032` (`CatalogQuestionPage.tsx` student explanation missing):**
   - *Repro:* Submitted explanations on `/solve/INT-6-01` were saved in `student_explanations`, yet the UI rendered `solution_explanation` labelled `"Explanation:"` and never displayed `result.explanation.text`.
   - *Fix:* Separated **Your submitted explanation** (with inline `<mark>` highlights, `"No written explanation was provided."`, `"Not analysed (language)"`) from **Suggested solution** / **Expected reasoning**; added `GET /api/v1/catalog/questions/{code}/latest-attempt` reload card, stale-result clearing, and `safety_stop` textarea clearing.
   - *Verification:* Covered by `frontend/tests/CatalogQuestionPage.test.tsx`, `frontend/e2e/platform.spec.ts` (`P6`), and `test_int_6_01_reasoning_latest_attempt_and_admin_rbac`.

7. **`AUDIT-033` (`INT-6-01` integer reasoning false negatives & false-positive prevention):**
   - *Repro:* Case A (`"I ignored the negative sign and treated -3 as positive 3. Then I added 3 and 5."`) returned `correct` with `0` findings because `INT-M01` was not loaded for `INT-6-01` and `INT-M01-C2` matched only `"ignore"`, not `"ignored"`. Case B (`"I added 3 and 5 to get 8, then kept the negative sign from -3."`) returned `inconclusive` because `INT-M02-C1`/`C2` lacked past-tense forms.
   - *Fix:* Scoped `INT-M01`/`INT-M02` cues in `content/catalog/catalog.json` (kept `draft`), added same-topic pattern scanning in `multi_diagnosis.py`, added negative-sign-retention guard on `INT-M02-C1`/`C3` (so `"added 3 and 5, then subtracted 6"` yields `findings: []` + `reasoning_not_validated`), and recognized `move N steps right/left` as a valid number-line cue.
   - *Verification:* Catalog 55-question `expected_reasoning` probe returned `[]` false positives; Cases Aâ€“H and `test_int_6_01_reasoning_latest_attempt_and_admin_rbac` passed.

8. **`AUDIT-034` (Teacher Review repeated `INT-6-01` rows):**
   - *Repro:* `data/roottrace.db` showed `19` `INT-6-01` rows (`14` identical Case C entries, `attempt_id` `11`â€“`24`, timestamps `08:36:56`â€“`08:41:34`, e.g., `#18` at `08:41:30.501` and `#19` at `08:41:30.794`).
   - *Finding:* Confirmed **genuine separate submissions**, NOT SQL join duplicates (`student_attempts.id` and `diagnosis_results.id` are strictly distinct for all `19` rows).
   - *Fix:* Exposed `attempt_id`, `selected_option_key`, and `created_at` on `GET /api/v1/teacher/reviews` and added an optional **"Latest attempt per student & question only"** checkbox in `TeacherDashboardPage.tsx` (default `false`; full history preserved).

9. **`AUDIT-035` (`Voice capture error: network`):**
   - *Finding:* Browser Web Speech API sends audio to a remote speech endpoint (unavailable offline/headless/restricted network).
   - *Fix:* Added `isVoiceSecureContext()`, explicit error mapping (`mapVoiceErrorMessage`), `try/catch` around `start()`, duplicate-session prevention, and unmount abort/stop cleanup in `frontend/src/lib/voice.ts` + `CatalogQuestionPage.tsx`. Covered by `frontend/tests/VoiceAndI18n.test.ts` (`4` new tests).
