# ADR-0003: Deterministic Diagnosis Rules, Negation, and Grounding

**Status:** Accepted (incorporates approved Decision 1)  
**Date:** 2026-12-19

## Context

RootTrace must produce deterministic, inspectable misconception evidence limited to the six authored items (`D01`–`D06`), quote exact substrings from the redacted explanation, handle clause-level negation, and avoid overclaiming.

## Decision

1. **Deterministic Fraction Checker:** Parse `a/b` with Python `fractions.Fraction` (never floats). Reject zero denominators, non-integers, mixed numbers, and signs in content. Support `max`, `equals <fraction>`, `text <string>`, and `visual_fraction <fraction>`.
2. **Language Gate:** Explanations containing Devanagari characters (`U+0900`–`U+097F`) are marked `not_analysed_language` and skipped by rule/verifier analysis.
3. **Clause Splitting & Masked Negation:** Split redacted text into clauses on `.`, `!`, `?`, `;`, `:`, `,`, and boundary words (`but`, `so`, `because`, `however`, `although`, `while`, `whereas`) while preserving exact character offsets. Mask each matched cue span with spaces before checking the containing clause for negation terms (`not`, `no`, `never`, `nor`, `none`, `nothing`, `cannot`, `wrong`, `incorrect`, `false`, `untrue`, `mistake`, `myth`, and `*n't`/`*n’t`/`*n‘t`).
4. **Grounding Split (Decision 1):**
   - **Deterministic rule spans:** Validate non-empty exact substring equality (`redacted[start:end] == quote`) and valid offsets. Do **not** enforce the three-token minimum, so valid two-token cues in Section 5.6 (e.g., `bigger bottom`, `two numbers`, `different sizes`) are retained.
   - **Gemini verifier spans:** Enforce the full Section 6.3 grounding check, including whitespace collapse, `<= 200` characters, **at least three tokens**, case-insensitive token-regex match against `redacted`, exact substring equality, and the same clause-level negation check.
5. **Choice-Only Separation:** A selected option's `maps_to` without an accepted text span produces a `pattern_check` only—never a finding, trace, or exercise.

## Consequences

- Two-token deterministic cues in Section 5.6 work without violating grounding, while LLM-proposed spans remain strictly constrained against short/hallucinated matches.
- Regression tests in M5 and M9 must verify both retention of valid two-token rule cues and rejection of `< 3`-token verifier spans.
- Keyword and clause rules remain limited on paraphrases and cross-clause negations; this is documented as a known limitation.
