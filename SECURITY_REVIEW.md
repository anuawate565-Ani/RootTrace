# RootTrace â€” Security & Privacy Review

**Review Date:** 2026-12-26
**Scope:** Local codebase, authentication, authorization, CSRF, rate limiting, data minimization, child-safety controls, exports, static analysis, containerization, and supply-chain dependencies.
**Important Note:** No external systems were probed, no real student data was used, and no secrets or `.env` values are included in this report.

---

## 1. Authentication & Session Security

| Control | Implementation | Status |
| --- | --- | --- |
| Password hashing | Stdlib `scrypt` (`N=16384, r=8, p=1`, random 16-byte salt, constant-time `hmac.compare_digest`) in `backend/app/auth/security.py` | **VERIFIED** |
| Session tokens | HMAC-SHA256 signed JWT-compatible tokens with server-side revocable `jti` stored in `auth_sessions` | **VERIFIED** |
| Production secret guard | `create_app()` raises `ValueError` when `APP_ENV=production` and `len(AUTH_SECRET_KEY.strip()) < 16` | **FIXED & VERIFIED** |
| Cookie flags | `rt_session`: `HttpOnly`, `SameSite=Lax`, `Secure` when `APP_ENV=production`; `rt_csrf`: readable double-submit cookie with matching `SameSite`/`Secure` flags | **FIXED & VERIFIED** |
| Session revocation | `POST /api/v1/auth/logout` sets `revoked_at`; admin user deactivation (`PATCH /api/v1/admin/users/{id}`) immediately sets `is_active=False` and revokes active `auth_sessions` rows | **FIXED & VERIFIED** |
| Demo accounts | Hidden (`[]`) on `GET /api/v1/auth/demo-accounts` and not seeded when `APP_ENV=production` | **VERIFIED** |

---

## 2. Authorization, RBAC & Child-Privacy Boundaries (`AUDIT-015`)

- **Closed public teacher self-registration:** `POST /api/v1/auth/register` rejects `role="teacher"` without a valid, unused, unexpired single-use `TeacherInvite` code (`403 teacher_invite_required` / `invalid_invite`). Invite codes are SHA-256 hashed in `teacher_invites` (`code_hash`) and never stored in plaintext. Optional `email_hint` restricts who may redeem the invite.
- **Admin registration blocked:** `RegisterIn.role` permits only `Literal["student", "teacher"]`; attempting `role="admin"` returns `422`.
- **Consent-gated class enrollment:** `POST /api/v1/teacher/classes/{class_id}/students` creates a `pending` `ClassMembership` invitation instead of granting unilateral active access. `GET /api/v1/teacher/students/{student_id}` requires `status == "active"`; students explicitly accept/decline via `POST /api/v1/student/invitations/{id}/respond` or opt in using a class join code.
- **Cross-tenant/IDOR protections:** Teachers can only access classes they own and active students in those classes; students can only access/modify their own goals, invitations, attempts, and linked `diagnosis_result_id` records (`403`/`404`); cross-class `assignment_id` submissions return `403`.
- **Admin Console RBAC:** All `/api/v1/admin/*` routes enforce `require_roles("admin")`; admin cannot deactivate their own account (`422`). Explicitly verified in `test_int_6_01_reasoning_latest_attempt_and_admin_rbac` with cookies cleared (`client.cookies.clear()`): `GET /api/v1/admin/overview`, `/users`, `/teacher-invites`, `/catalog-summary` return `401` anonymous, `403` student/teacher, `200` admin; `PATCH /api/v1/admin/users/1` returns `403` for teachers.
- **Latest-attempt isolation & safety-stop non-leakage:** `GET /api/v1/catalog/questions/{code}/latest-attempt` enforces `require_roles("student")`, scopes strictly to `user.id` (`401` anonymous, `403` teacher), and returns `explanation.text = None` with zero leaked terms when the latest attempt triggered `safety_stop`. On the frontend, `CatalogQuestionPage.tsx` clears the typed explanation textarea immediately on `safety_stop`.
- **Two-reviewer graph approval:** `ConceptEdge` approval requires two distinct authenticated user IDs (`reviewer_1_user_id != reviewer_2_user_id`) and a rationale of at least 8 characters.

---

## 3. CSRF, Origin, Headers & Exports (`AUDIT-003`, `AUDIT-011`, `AUDIT-020`)

- **CSRF middleware (`backend/app/main.py`):** On `POST`/`PUT`/`PATCH`/`DELETE` under `/api/`, non-Bearer requests validate `Origin` (or `Referer` if `Origin` absent) against the request host, `ALLOWED_ORIGINS`, and (only in `development`/`demo`) localhost dev origins; sandboxed `"null"` and cross-origin requests return `403 csrf_origin_rejected`. Cookie-authenticated state-changing endpoints require `X-CSRF-Token` matching the `rt_csrf` cookie via `hmac.compare_digest` (`403 csrf_token_invalid`). Stateless anonymous endpoints (`/api/v1/diagnoses`, `/api/v1/exercises/*`) and auth-entry endpoints (`/auth/login`, `/auth/register`) skip double-submit while keeping strict `Origin`/`Referer` enforcement.
- **Security headers:** All responses include `X-Request-Id`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`. All `/api/` responses include `Cache-Control: no-store` so shared school devices do not cache student reports or explanations.
- **CSV formula injection (`AUDIT-003`):** Both CSV export endpoints prefix cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r` with `'`.
- **Static file path traversal (`backend/app/static.py`):** Resolves candidate paths and verifies `resolved_dist in candidate.parents`.
- **Body size caps:** `4 KB` on legacy MVP endpoints, `16 KB` on platform endpoints (`413 payload_too_large`).

---

## 4. Rate Limiting (`AUDIT-007`, `AUDIT-014`)

- **Shared backend (`DatabaseRateLimiter`):** Stores fixed-window counters in `rate_limit_buckets` via SQLAlchemy so multiple processes/workers sharing the database enforce consistent limits (SQLite in dev, PostgreSQL in production), with automatic in-memory fallback logging only `error_type` on DB failure.
- **NAT-friendly keying:**
  - `/auth/login`: `login:ip:{ip}` (`20/60s`) AND `login:acct:{sha256(email)[:16]}` (`10/60s`).
  - `/auth/register`: `reg:ip:{ip}` (`15/60s`).
  - `/catalog/questions/{code}/attempt`: `diag:user:{user.id}` when authenticated, else `diag:ip:{ip}` (`30/60s`).
  - `/diagnoses`: `diag:ip:{ip}` (`30/60s`).
  - `/catalog/exercises/{code}/attempt` & `/exercises/*`: `ex:user:{user.id}` when authenticated, else `ex:ip:{ip}` (`60/60s`).
- **Remaining caveat:** Fixed-window buckets can permit brief bursts across a minute boundary; for high-scale public hosting, consider adding edge WAF/Redis rate limiting and periodic pruning of expired `rate_limit_buckets` rows.

---

## 5. Privacy, Redaction & Safety (`AUDIT-017`)

- **PII redaction:** Emails, URLs, Indian mobile numbers, 12-digit grouped identifiers, and PAN tokens are replaced with `[removed]` prior to cue matching or optional verifier calls. Fractions, decimals, calculations, and dates are preserved. Redaction is **not** anonymisation (names/school names/roll numbers in free text cannot be reliably detected).
- **Safety stop:** Whole-word case-insensitive match with zero-width character removal (`\u200b-\u200f`, `\u2060`, `\ufeff`) and whitespace collapsing (`backend/app/engine/safety.py`). On hit: analysis halts, zero correctness/findings/text are returned or stored, and safety-stop entries are excluded from Mistake Journals, teacher views, and CSV/JSON exports.
- **Static security scan (2026-12-26):** Zero hits for `eval()`, `exec()`, raw SQL f-strings, `dangerouslySetInnerHTML`, `shell=True`, `pickle.load`, or `yaml.load` across `backend/app`, `frontend/src`, and `api`.
- **Container & ignore hardening:** Dockerfile runs as non-root `appuser` (`uid=100`, verified live), includes `HEALTHCHECK`, and `.dockerignore` + `.vercelignore` exclude `.env*`, `data/`, and `test-results/`.
- **Logs:** Structured JSON lines log `request_id`, `route`, `status`, and `latency_ms` â€” never explanation text, matched terms, emails, tokens, or API keys.

---

## 6. Supply-Chain Dependencies

- **Frontend (`npm --prefix frontend audit`):** **`found 0 vulnerabilities`** after upgrading `vitest` (`4.1.12`, removing `tinypool` and patching `@vitest/mocker`) and `jsdom` (`31.3.0`, pulling `parse5@8.1.1`). Zero production dependency vulnerabilities.
- **Lifecycle scripts:** `esbuild@0.25.12` postinstall script is standard Vite tooling; no suspicious lifecycle scripts identified.
- **Python dependencies:** Runtime packages (`fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `httpx`, `sqlalchemy`, `alembic`, `psycopg[binary]`) are synchronized between `backend/pyproject.toml` and `requirements.txt`.

---

## 7. External Requirements Before Real-School / Child Deployment

These items **cannot** be satisfied by code alone and remain mandatory external gates:

1. **Human safeguarding review (`content/safety/terms.json`):** Currently `"status": "placeholder"` with `"terms": []`. A qualified safeguarding reviewer must author/approve real terms and verify any regional helpline numbers before inserting them.
2. **Verifiable parental consent & institutional authorization:** New student accounts start as `parental_consent_pending`. Real-school deployment requires legal/DPDP-compliant guardian consent workflows, data retention/deletion SLAs, and institutional agreements.
3. **Production secrets & TLS:** Configure a strong random `AUTH_SECRET_KEY`, HTTPS termination (`Secure` cookies), PostgreSQL `DATABASE_URL` with least-privilege credentials, and keep `LLM_ENABLED=false` unless data-use terms are verified and signed off.
