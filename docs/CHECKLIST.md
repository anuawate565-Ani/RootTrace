# RootTrace — M0 Repository & Specification Checklist

**Audit Date:** 2026-12-19  
**Workspace:** `C:\Users\Aniruddha\Downloads\RootTrace`  
**Git Remote:** `origin` → `https://github.com/anuawate565-Ani/RootTrace.git`  
**Branch:** `main` (no commits yet)

---

## 1. Existing Repository State

| Area | Current State | Notes |
|---|---|---|
| Repository root | Empty except `.git/` | Freshly cloned empty GitHub repository on `main` |
| Backend (`backend/`) | Missing | To be scaffolded in M1 |
| Frontend (`frontend/`) | Missing | To be scaffolded in M1 |
| Content (`content/`) | Missing | To be authored as `draft` in M2 |
| Scripts (`scripts/`) | Missing | To be added in M1 (`dev.sh`) and M10 (`smoke.sh`, `check_claims.py`, `status.py`) |
| Docs (`docs/`) | M0 files only | Created in M0 (`CHECKLIST.md`, `DECISIONS/0001–0005`, `MODEL_SELECTION.md`, `OPEN_QUESTIONS.md`) |
| Container / CI | Missing | `Dockerfile`, `.dockerignore`, `.github/workflows/ci.yml` to be added in M1 |

## 2. Existing Tests & Lint Commands

- No existing code, dependency manifests, lint configs, or test suites exist in the repository at M0.
- No lint or test commands could be run at M0; baseline verification will begin in M1 once the backend and frontend scaffolds are created.

## 3. Local Environment Audit

| Tool | Detected Version | Spec Target / Status |
|---|---|---|
| Git | `2.56.1.windows.2` | Ready |
| Python | `3.13.14` | Spec targets `3.12` (Docker will pin `python:3.12-slim`; local `3.13.14` retained untouched, compatibility to be verified in M1/M2) |
| Node.js | `v26.15.0` | Non-LTS; retained untouched, Vite/React/TS compatibility to be verified in M1 |
| npm | `11.21.3` | Ready |
| WSL | `2.7.12.0` (Kernel `6.18.33.2-2`) | Suitable for Docker Desktop WSL 2 backend |
| Docker / Compose | Not detected | **Blocker for M1/M10 container verification** until Docker Desktop is manually installed |

## 4. Specification Conflicts & Resolutions Recorded at M0

1. **Three-token grounding minimum vs. two-token rule cues (Sections 5.6 & 6.3)**
   - *Conflict:* Section 6.3 states grounding rejects spans with fewer than three tokens and applies to verifier spans and as a self-check on rule spans, whereas Section 5.6 defines valid two-token cues (`bigger (bottom|denominator)`, `(higher|bigger) (top|numerator)`, `two (separate )?numbers`, `(separate|different) numbers`, `different sizes`).
   - *Resolution (Approved):* Deterministic rule spans validate non-empty exact substring equality (`redacted[start:end] == quote`) and offsets without enforcing the three-token minimum. Gemini verifier spans enforce the three-token minimum and all Section 6.3 grounding checks. Recorded in `docs/DECISIONS/0003-diagnosis-rules.md`.
2. **`APP_ENV` enum for production verifier gate (Sections 2.6, 11.2 & M10)**
   - *Conflict:* Sections 2.6 and 11.2 require production to refuse `LLM_ALLOW_REAL_STUDENT_DATA=true`, and M10 uses `APP_ENV=demo`, without enumerating all `APP_ENV` values.
   - *Resolution (Approved):* `APP_ENV` is constrained to `development | demo | production`, defaulting to `development`. Startup fails if `APP_ENV=production` and `LLM_ALLOW_REAL_STUDENT_DATA=true`. Recorded in `docs/DECISIONS/0005-llm-use.md`.
3. **Exercise `text` check schema consistency (Sections 5.7 & 5.8)**
   - *Note:* Section 5.8 uses `check: text` on `E01`, `E03`, `E06`; M2/M7 will standardize `text <target>` syntax across items and exercises (falling back to `option.label` when `option.text` is omitted).
4. **Placeholder & external review items (Sections 2.5, 5.2, 5.4, 15)**
   - All content items, misconceptions, exercises, and prerequisite edges start as `draft`. `content/safety/terms.json` and `content/safety/message.md` remain placeholders until human safeguarding review. External dependencies are tracked in `docs/OPEN_QUESTIONS.md`.
