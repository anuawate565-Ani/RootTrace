# ADR-0005: Optional Gemini Verifier, Gate, and Environment Controls

**Status:** Accepted (incorporates approved `APP_ENV` decision)  
**Date:** 2026-12-19

## Context

Rule-based regexes miss valid student paraphrases. An optional LLM verifier can propose additional evidence spans, but only under strict privacy, determinism, and fallback guarantees (Sections 2.6 and 11).

## Decision

1. **Single Optional Provider, Off by Default:** Gemini only, called via its documented REST endpoint and `httpx` with `temperature=0` and `max_output_tokens=300`. `LLM_ENABLED` defaults to `false`. No second provider (e.g., Groq) or embeddings are used; rules-only is always the complete fallback.
2. **Environment Enum (`APP_ENV`):** `APP_ENV` is constrained to `development | demo | production`, defaulting to `development`.
3. **Verifier Data Gate:** The verifier may receive text only when `LLM_ENABLED=true` AND either:
   - `(a)` the trimmed explanation is identical to an authored synthetic demo case; or
   - `(b)` `LLM_ALLOW_REAL_STUDENT_DATA=true` AND `docs/PRIVACY.md` records Gemini's verified data-use terms with date and reviewer.
   Startup **rejects** configuration where `APP_ENV=production` and `LLM_ALLOW_REAL_STUDENT_DATA=true`.
4. **Scope & Validation:** The verifier runs at most once per diagnosis, only for candidates with no accepted rule span and no negated match, receiving only the redacted explanation and candidate statements. Output is validated with Pydantic (`extra="forbid"`), Section 6.3 grounding (including `>= 3` tokens), and clause-level negation.
5. **Resilience & Secret Hygiene:** In-memory circuit breaker disables the verifier for 120 seconds after 3 consecutive failures (with 1 retry after 1 second on HTTP `429`/`503`). API keys live only in server environment variables; CI scans the built frontend for key-like strings.

## Consequences

- Rules-only mode (`LLM_ENABLED=false`) is deterministic, requires no API keys, and produces identical output whether or not M9 is enabled.
- Production deployments cannot accidentally enable real student data transmission to the LLM provider.
- Gemini endpoint, model ID, auth header, and data-use terms must be verified at M9 build time and recorded in `docs/VERIFICATION.md` and `docs/PRIVACY.md`.
