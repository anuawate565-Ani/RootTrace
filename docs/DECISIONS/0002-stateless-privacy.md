# ADR-0002: Stateless Processing, Privacy, Redaction, and Safety Stop

**Status:** Accepted  
**Date:** 2026-12-19

## Context

RootTrace processes free-text explanations from students in Classes 5–8 without onboarding, accounts, or parental consent flows in the MVP. Strict privacy and safeguarding boundaries are binding (Section 2).

## Decision

1. **Zero Persistence:** Student explanations exist only in memory for the duration of a single HTTP request. Nothing is written to disk, databases, caches, or logs. The browser keeps typed text only in component state (no `localStorage`, `sessionStorage`, or cookies) and clears it on navigation.
2. **No Tracking:** No cookies, analytics, third-party scripts, external fonts, or embeds.
3. **Structured Safe Logging:** Emit JSON lines containing only `request_id`, `route`, `status`, and `latency_ms` (plus verifier provider name and outcome when invoked). Never log explanation text, matched words, redaction matches, provider response bodies, or API keys.
4. **Pre-Analysis Redaction:** Before any analysis or optional verifier call, replace `email`, `url`, `mobile` (Indian 10-digit 6–9 numbers with optional `+91`/`0` prefix and math/digit boundary guards), `identifier_12` (three 4-digit groups), and `pan` with `[removed]`, reporting only category names. Never redact fractions, decimals, mixed numbers, calculations, times, dates, or bare digit runs by length.
5. **Safety Stop:** Whole-word, case-insensitive check against `content/safety/terms.json` (placeholder until human safeguarding review). On a match, halt immediately with no correctness check, no analysis, no LLM call, no matched term in response/logs, and return only `content/safety/message.md`.
6. **Abuse Limits:** Enforce a 4 KB request body limit and per-IP in-memory rate limits (20 diagnoses/min, 60 exercise attempts/min).
7. **Consent Boundary:** No fake consent checkboxes or compliance claims; DPDP Act 2023 obligations remain an external legal dependency tracked in `docs/OPEN_QUESTIONS.md`.

## Consequences

- No student history or cross-request tracking is possible.
- Redaction cannot reliably catch names, school names, roll numbers, or free-form identifiers; this limit is stated explicitly in `docs/SAFETY.md` and the UI.
- Tests must verify math preservation on redaction and zero PII/explanation leakage in logs.
