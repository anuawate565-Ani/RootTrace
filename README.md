---
title: RootTrace
emoji: 🔍
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---


# RootTrace

**Find the idea behind the answer.**

[![CI](https://github.com/anuawate565-Ani/RootTrace/actions/workflows/ci.yml/badge.svg)](https://github.com/anuawate565-Ani/RootTrace/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-3776AB)
![Node](https://img.shields.io/badge/node-22-339933)
![React](https://img.shields.io/badge/react-19-61DAFB)

RootTrace is a mathematics diagnostic and interactive visual learning platform for Classes 5–8. It preserves the original stateless `/api/v1/diagnoses` fraction MVP (`D01`–`D06`) while adding a persistent SQLAlchemy 2.0 + Alembic platform (`55` draft questions across `26` draft topics), role-based Student/Teacher/Admin portals, Three.js 3D + accessible 2D SVG math visualizers, and consent-gated classroom workflows.

> **Status (2026-12-26, base commit [`e48663c`](https://github.com/anuawate565-Ani/RootTrace/commit/e48663c5c89d7be173e56986bb036abc7ea5f563) + uncommitted platform & remediation changes).**
> All educational content is `draft`. All `19` prerequisite edges are `draft`; **zero edges are approved**. `content/safety/terms.json` is an empty placeholder until safeguarding review. Accuracy has not been measured. The optional Gemini verifier is disabled by default (`LLM_ENABLED=false`). No live hosted deployment has been verified (local Docker image build & smoke test passed).

### Highlights & architecture at a glance

- **Key capabilities:** `6` legacy fraction MVP items (`D01`–`D06`) plus `49` multi-topic Classes 5–8 items (`55` total); deterministic `fractions.Fraction` and exact numeric checking; English free-text reasoning (`<= 500` chars) or structured reasoning choices; PII redaction, zero-width-normalized safety screen, Devanagari detection (transparent notice, text kept in editor), and clause/cross-clause masked negation; grounded substring quotes; approved-only prerequisite tracing; 2-attempt corrective exercises (`22` total); Student, Teacher, and Admin portals; EN/HI/MR UI labels + Web Speech voice wrapper; and 6 interactive math visualizers (`Three.js` + 2D SVG fallback).
- **Architecture at a glance:** Single-origin deployment — **FastAPI** serves both `/api/v1/*` JSON endpoints and the built **React 19 + TypeScript + Vite + Tailwind CSS v4** SPA from `frontend/dist`. Database uses **SQLAlchemy 2.0 + Alembic** (`26` tables, local SQLite default `./data/roottrace.db`, PostgreSQL-ready via `DATABASE_URL`). `Dockerfile` builds and runs as non-root `appuser` on port `7860`; `vercel.json` + `api/index.py` provide an unverified Vercel packaging config.
- **Audit & verification reports:** [`FINAL_AUDIT_REPORT.md`](FINAL_AUDIT_REPORT.md) · [`AUDIT_FINDINGS.md`](AUDIT_FINDINGS.md) · [`TEST_RESULTS.md`](TEST_RESULTS.md) · [`SECURITY_REVIEW.md`](SECURITY_REVIEW.md) · [`IMPLEMENTATION_PROGRESS.md`](IMPLEMENTATION_PROGRESS.md)

---

## Table of contents

- [Why RootTrace exists](#why-roottrace-exists)
- [What RootTrace actually does](#what-roottrace-actually-does)
- [What RootTrace does not claim](#what-roottrace-does-not-claim)
- [Core features](#core-features)
- [Architecture](#architecture)
- [Diagnosis pipeline in detail](#diagnosis-pipeline-in-detail)
- [Findings versus pattern checks](#findings-versus-pattern-checks)
- [Prerequisite concept tracing](#prerequisite-concept-tracing)
- [Exercise feedback loop](#exercise-feedback-loop)
- [AI and ML architecture](#ai-and-ml-architecture)
- [Educational content model](#educational-content-model)
- [Privacy, safety and data handling](#privacy-safety-and-data-handling)
- [Project structure](#project-structure)
- [Installation and local development](#installation-and-local-development)
- [Environment variables](#environment-variables)
- [API reference](#api-reference)
- [Testing and quality gates](#testing-and-quality-gates)
- [Deployment](#deployment)
- [Current limitations](#current-limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Acknowledgements](#acknowledgements)

---

## Why RootTrace exists

Most practice software stops at the score. A student picks `1/8` when asked whether `1/8` or `1/4` is greater, the item turns red, and the next question loads. The score records *that* the answer was wrong and says nothing about *why*.

Two students can produce the same wrong answer from completely different reasoning:

- Student A compares denominators as if they were whole numbers: "8 is bigger than 4, so 1/8 is bigger." The pieces themselves never enter the model.
- Student B knows denominators mean piece size, seconds-guesses themselves under time pressure, and picks `1/8` without holding that whole-number rule.

Only a student showing that reasoning needs targeted review of what the denominator counts. A bare right/wrong tally cannot separate the two.

RootTrace asks the follow-up question instead:

> **Why might the student have chosen that answer, and which prerequisite concept is worth revisiting?**

Concretely, for the question *"Which is greater, 1/8 or 1/4?"* with the explanation *"1/8 is greater because 8 is greater than 4."*, RootTrace:

1. Checks the answer deterministically with exact `fractions.Fraction` arithmetic and reports `1/4` as correct.
2. Locates the cue `8 is greater than 4` in the explanation and returns its exact character offsets.
3. Attributes it to misconception `M01` — *Bigger bottom number, bigger fraction*.
4. Names the suspected gap concept `F2` — *What the top and bottom numbers count*.
5. Attempts a prerequisite trace from `F2` to `F5`. Because zero edges are approved yet, it honestly answers *"No reviewed prerequisite path is available yet."*
6. Attaches authored exercise `E01` (*Pizza slices*) with a hint and a worked explanation.

Three design commitments follow from that example:

- **Answer correctness alone is insufficient.** The choice narrows the candidate set; it never confirms a finding.
- **Prerequisite concepts matter more than item-level repair.** A misconception is a symptom; the gap concept is the target.
- **Evidence beats generated prose.** Every confirmed finding is anchored to a substring of the student's own redacted text, at exact offsets.

---

## What RootTrace actually does

| Stage | Implemented behaviour |
|---|---|
| Answer check | Exact rational comparison via `fractions.Fraction`. No floats anywhere. |
| Explanation intake | English free text up to 500 characters, or one of four authored reasoning options. |
| Redaction | Emails, URLs, phone numbers, 12-digit identifiers and PANs replaced with `[removed]` before analysis. |
| Safety screen | Whole-word match against `content/safety/terms.json`; on hit, analysis halts. |
| Language gate | Devanagari input (`U+0900`–`U+097F`) is detected and marked `not_analysed_language`. |
| Cue matching | Per-item compiled regexes, restricted to the candidate misconceptions of that item. |
| Negation filter | Clause-scoped, masked over the matched cue span (`not`, `no`, `never`, `cannot`, `*n't` contractions, and related terms). |
| Grounding | Exact substring equality and valid offsets required. |
| Output | Findings with quotes and spans, pattern checks, `not_confirmed` reasons, notices. |
| Trace | Approved-edge-only BFS over the concept graph. |
| Follow-up | One authored corrective exercise per misconception, two attempts, hint then explanation. |

---

## What RootTrace does not claim

The repository enforces its own claims policy. [`scripts/check_claims.py`](scripts/check_claims.py) scans product code and documentation (`frontend/src`, `backend/app`, `README.md`, [`docs/PITCH.md`](docs/PITCH.md), and [`docs/DEMO.md`](docs/DEMO.md)) and fails CI if ungrounded efficacy slogans or bare accuracy percentages appear.

RootTrace **may** state that:

- it identifies patterns in written reasoning and quotes the supporting words;
- it suggests an idea to practise from an authored, draft prerequisite map;
- it shows a prerequisite path only when two named human reviewers have approved every edge on that path;
- accuracy has not been measured.

RootTrace **does not** claim:

- any measured classroom efficacy, accelerated study pace, or comparative outcome advantage;
- any quantitative score of a student's internal knowledge state, arithmetic fluency, or curriculum readiness;
- any definitive proof of underlying mental models or repaired foundations from a single six-item demo;
- mind-reading or certainty beyond quoted strings in the submitted explanation;
- any benchmark accuracy percentage — no labelled evaluation dataset exists yet.

---

## Core features

### A. Six-question mathematics demo

`content/items.json` holds six synthetic fraction items, `D01`–`D06`. Each targets one authored misconception (`M01`–`M06`) and carries two or three answer options (`D01`–`D02` have two; `D03`–`D06` have three), four reasoning options (`R1`–`R4`), and a deterministic check (`max`, `equals`, `text`, or `visual_fraction`).

At startup, `backend/app/content/loader.py` refuses to boot if an item has fewer than two or more than three options, more than four candidate misconceptions, duplicate option IDs, fewer than three applicable cue patterns per misconception, cue patterns containing clause boundaries, or a correctness check that does not resolve to exactly one option.

### B. Two mutually exclusive explanation modes

The question page exposes a `role="group"` toggle with `aria-pressed` state:

| Mode | UI Input | Submitted field |
|---|---|---|
| *Choose an option* | One of four authored reasoning options per item (`correct`, `misconception`, `alternative`, or `unsure` in `content/items.json`) | `reasoning_option_id` (`explanation` is `null`) |
| *Type explanation* | Free text, 500-character browser `maxLength` and server validation cap | `explanation` (`reasoning_option_id` is `null`) |

Switching modes clears the *other* mode's input and drops any stale result and exercise progress: switching to *Type explanation* clears the reasoning selection; switching back clears the typed text. The selected answer option survives the switch.

Selecting a reasoning option never generates a confirmed finding, quote, or span. Picking the misconception reasoning option (`*_R2`) produces a tentative **pattern check** only, inviting the student to write an explanation in their own words. Note also that `GET /api/v1/items` strips `kind` and `maps_to` metadata so internal rules remain server-side.

### C. Deterministic diagnosis engine

`backend/app/engine/` is plain Python. The pipeline order in `pipeline.py` is fixed:

1. Item and option validation (`item_id`, `option_id`).
2. Optional `reasoning_option_id` validation against the same item.
3. Explanation whitespace trimming and 500-character cap check.
4. Correctness resolution via precomputed `Fraction` results.
5. Candidate misconception set derivation from the item's answer options and reasoning options.
6. Safety stop (halts before language check, redaction, cues, or verifier).
7. Devanagari language gate (`not_analysed_language`).
8. Redaction of five PII categories before span extraction.
9. Clause segmentation preserving character offsets.
10. Cue matching with masked clause negation.
11. Optional Gemini verifier pass (only if `LLM_ENABLED=true`, gate open, and unconfirmed candidates remain).
12. Evidence aggregation into findings, pattern checks, and `not_confirmed`.
13. Notice derivation (`personal_details_removed`, `explanation_conflicts_with_answer`, `more_reasoning_needed`, etc.).

### D. Evidence-grounded findings

A selected wrong answer alone never confirms a misconception. `aggregate_evidence()` requires an accepted text span before it will emit a `FindingOut`:

```python
has_text = len(m_spans) > 0
has_choice = selected_maps_to == mid

if has_text:
    strength = "choice_and_explanation" if has_choice else "explanation_only"
```

Consequences:

- Wrong option **with** matching explanation → finding, strength `choice_and_explanation`, quote plus span, gap concept, trace, exercise.
- Wrong option **without** explanation → pattern check only (*"Your answer matches a common idea. Explain your thinking to check it."*), plus notice `more_reasoning_needed`.
- Right option **with** matching explanation → finding at strength `explanation_only`, plus notice `explanation_conflicts_with_answer`.
- Right option **with** negated misconception explanation → no finding; `not_confirmed` records `{"misconception_id": ..., "reason": "negated"}`.

Every accepted span is echoed in `explanation.highlights` with `source: "rule"` or `"verifier"`, sorted by start offset. The frontend re-validates offsets and skips overlapping spans before rendering `<mark>` elements, so any invalid offset degrades cleanly to plain text.

### E. Prerequisite concept tracing

`content/concepts.json` defines six concepts (`F1`–`F6`) and six directed edges. `compute_trace()` runs breadth-first search from `suspected_gap` to `observed_concept` over **approved edges only**, sorting target IDs deterministically at each step.

Three statuses exist: `reviewed_path`, `no_reviewed_path`, and `not_needed` (`D05` returns `not_needed` because `M05` has `suspected_gap == observed_concept == F1`).

**Current state: six edges, all `draft`, zero approved.** Findings for `D01`–`D04` and `D06` therefore render *"No reviewed prerequisite path is available yet."* `GET /api/v1/health` reports edge counts at runtime.

### F. Authored corrective exercises

One exercise per misconception (`E01`–`E06`), each with three options and a deterministic check (`text` or `equals`). Attempt semantics:

| Attempt | Result |
|---|---|
| 1, incorrect | `hint` only. Answer and explanation withheld. |
| 2, incorrect | `explanation` plus `correct_option_id`. |
| Any, correct | `explanation` only. |

`GET /api/v1/exercises/{id}` omits `check`, `hint`, and `explanation`. Attempt state is tracked in React component state on the client; the server validates `attempt` as `Literal[1, 2]` and checks option membership.

### G. Safety and privacy

Redaction runs before cue matching and before any verifier call. Access logs emit JSON lines containing only `request_id`, `route`, `status`, `latency_ms` (and `provider` / `outcome` on verifier calls) — never student text, matched words, redaction hits, provider bodies, or keys.

On a safety keyword match, analysis halts immediately and returns `safety_message` with `correctness: null`, empty `findings`, empty `pattern_checks`, and `explanation.status: "safety_stop"`.

### H. Responsive and accessible interface

- Mobile-first Tailwind CSS layout, `min-h-11` (44 px) touch targets, responsive column layout, and zero horizontal overflow verified at `390 × 844` in Playwright `E8`.
- Labelled `Primary` desktop nav and collapsible mobile nav with `aria-expanded` / `aria-controls`.
- `role="group"` + `aria-pressed` on the explanation-mode switch, `fieldset` / `legend` on option groups, `aria-live="polite"` on feedback regions, keyboard-only completion (`E6`), and automated axe-core scans (`E7`).

---

## Architecture

Single service, single origin, one container image. FastAPI serves `/api/v1/*` and the built React bundle from `frontend/dist`; no CORS middleware is configured because both originate from the same host ([ADR-0001](docs/DECISIONS/0001-architecture.md)).

```mermaid
flowchart TB
  subgraph Client["Student browser"]
    UI["React 19 SPA<br/>built by Vite into frontend/dist"]
  end
  subgraph Img["Single service, single origin"]
    MW["Middleware<br/>X-Request-Id and 4 KB body cap"]
    API["FastAPI app<br/>backend/app/main.py"]
    RT["Routers under /api/v1"]
    ENG["Deterministic engine<br/>backend/app/engine"]
    LOAD["Content loader<br/>validated once at startup"]
    SPA["Static mount and SPA fallback"]
    VER["Optional Gemini verifier<br/>disabled by default"]
  end
  JSON[("content/*.json<br/>docs/REVIEWS/*.md")]
  UI -->|"fetch /api/v1/*"| MW
  UI -->|"GET non-API paths"| SPA
  MW --> RT --> ENG
  LOAD --> JSON
  ENG --> LOAD
  ENG -.->|"LLM_ENABLED=true and gate open"| VER
```

Content is loaded and validated inside `create_app()`. Malformed JSON, graph cycles, dangling IDs, unlogged approvals, or ambiguous checks fail startup immediately.

### Stack

| Layer | Choice | Version constraint (`pyproject.toml` / `package.json`) |
|---|---|---|
| Python | Python 3.12 (`python:3.12-slim` image) | `requires-python = ">=3.12"` |
| Backend API | FastAPI, Uvicorn | `fastapi>=0.115.0,<1.0.0`, `uvicorn[standard]>=0.32.0,<1.0.0` |
| Validation & config | Pydantic v2, pydantic-settings | `pydantic>=2.9.0,<3.0.0`, `pydantic-settings>=2.6.0,<3.0.0` |
| Outbound HTTP | httpx | `>=0.27.0,<1.0.0` |
| Frontend UI | React, React DOM, React Router | `^19.0.0`, `^19.0.0`, `^7.1.0` |
| Frontend build & CSS | Vite, TypeScript, Tailwind CSS v4 | `^6.0.11`, `^5.7.2`, `^4.0.0` |
| Test suites | pytest, Vitest, React Testing Library | `>=8.3.0,<9.0.0`, `^3.0.4`, `^16.2.0` |
| E2E & accessibility | Playwright, `@axe-core/playwright` | `^1.66.1`, `^4.14.1` |
| Lint & static types | Ruff, Mypy (strict), ESLint | `>=0.8.0,<1.0.0`, `>=1.13.0,<2.0.0`, `^9.18.0` |

TypeScript compiles with `strict`, `noUnusedLocals`, `noUnusedParameters`, and `noFallthroughCasesInSwitch`. Mypy runs with `strict = true`.

### Request lifecycle

```mermaid
sequenceDiagram
  autonumber
  participant B as Browser
  participant M as Middleware
  participant R as Route handler
  participant L as In-memory limiter
  participant P as run_diagnosis
  participant C as Content bundle
  B->>M: POST /api/v1/diagnoses
  M->>M: assign request_id and check 4 KB cap
  alt body over 4 KB
    M-->>B: 413 payload_too_large
  else body within limit
    M->>R: forward
    R->>L: allow client IP
    alt bucket exhausted
      L-->>R: false
      R-->>B: 429 rate_limited
    else allowed
      R->>P: bundle, body, settings, breaker
      P->>C: resolve item, option, reasoning option
      alt unknown ID or over 500 chars
        P-->>B: 422 validation_failed
      else valid input
        P->>P: safety, language, redaction, cues, aggregate
        P-->>B: 200 DiagnosisOut
      end
    end
  end
  M->>M: log route, status, latency_ms, request_id
```

Every response sets `X-Request-Id`, matching `error.request_id` on failures.

---

## Diagnosis pipeline in detail

```mermaid
flowchart TD
  A["POST body validated by Pydantic<br/>extra fields forbidden"] --> B{"item_id known?"}
  B -->|no| B1["422 validation_failed"]
  B -->|yes| C{"option_id belongs to item?"}
  C -->|no| B1
  C -->|yes| D{"reasoning_option_id valid?"}
  D -->|no| B1
  D -->|yes or absent| E{"explanation over 500 chars?"}
  E -->|yes| B1
  E -->|no| F["Resolve correctness<br/>Fraction arithmetic"]
  F --> G{"Explanation empty?"}
  G -->|yes| G1["Choice-only aggregation<br/>pattern checks only"]
  G -->|no| H{"Safety term matched?"}
  H -->|yes| H1["safety_stop<br/>no correctness, no findings"]
  H -->|no| I{"Contains Devanagari?"}
  I -->|yes| I1["not_analysed_language"]
  I -->|no| J["Redact PII categories<br/>report category names only"]
  J --> K["Split into clauses<br/>preserve offsets"]
  K --> L["Match candidate cues<br/>exact substring self-check"]
  L --> M{"Negation in same clause<br/>outside the span?"}
  M -->|yes| M1["Record negated, drop span"]
  M -->|no| N["Accept span as rule evidence"]
  M1 --> O{"LLM enabled, gate open,<br/>and candidates remain?"}
  N --> O
  O -->|yes| O1["One verifier call<br/>ground and re-check negation"]
  O -->|no| P["Aggregate"]
  O1 --> P
  G1 --> P
  P --> Q["Findings need a span<br/>choices alone become pattern checks"]
  Q --> R["200 DiagnosisOut"]
```

Key design invariants:

- **Candidate restriction:** Only misconceptions referenced by *that item's* answer options or reasoning options can fire. Cue patterns are compiled per item at startup.
- **Cue boundary guard:** `loader.py` rejects any cue containing `.`, `!`, `;`, `:`, `,`, literal `?`, or boundary words (`but`, `so`, `because`, `however`, `although`, `while`, `whereas`).
- **Placeholder expansion:** Numeric tokens like `{wrong_den}` and `{right_den}` are resolved from each item's own options at load time.
- **Negation masking:** The matched cue span is replaced with spaces before scanning the containing clause for word-bounded negation terms (`not`, `no`, `never`, `nor`, `none`, `nothing`, `cannot`, `wrong`, `incorrect`, `false`, `untrue`, `mistake`, `myth`, and `*n't` / `*n’t` / `*n‘t`). Thus cues containing internal negation (e.g., `"don't need to be the same"` in `M05`) still match unless negated externally (e.g., `"it is not true that pieces don't need to be the same"`).
- **Grounding asymmetry ([ADR-0003](docs/DECISIONS/0003-diagnosis-rules.md)):** Deterministic rule spans require non-empty exact substring equality (`redacted[start:end] == quote`) so valid two-token cues (such as `"different sizes"`) are preserved; Gemini verifier spans additionally require `>= 3` tokens and `<= 200` characters.

`not_confirmed` records why an unconfirmed candidate was not elevated (`negated`, `ungrounded`, or `not_found_by_verifier`), displayed in *How RootTrace decided*.

### Notices

| Notice | Trigger |
|---|---|
| `more_reasoning_needed` | Incorrect answer and `findings` is empty |
| `personal_details_removed` | One or more PII categories were redacted |
| `explanation_conflicts_with_answer` | Correct answer yet explanation produced a finding |
| `not_analysed_language` | Devanagari characters detected (`U+0900`–`U+097F`) |
| `llm_skipped` | `LLM_ENABLED=true`, candidates remain, and gate is closed |
| `llm_unavailable` | Verifier called but returned `None` (timeout, HTTP error, invalid schema, or open circuit) |

---

## Findings versus pattern checks

| Aspect | Finding (`FindingOut`) | Pattern check (`PatternCheckOut`) |
|---|---|---|
| Trigger | Accepted explanation span (rule or grounded verifier) | Answer option or reasoning option maps to candidate, with no accepted span |
| Quote and span offsets | Yes | No |
| Suspected gap and trace | Yes | No |
| Corrective exercise | Yes | No |
| Strength field | `choice_and_explanation` or `explanation_only` | n/a |
| UI heading / badge | *"We found a possible misconception"* | *"Your answer suggests a possible pattern"* / *"Not confirmed yet"* |

A pattern check never unlocks Step 3 (*Trace*) or Step 4 (*Practice*) in the UI stepper; Step 3 requires at least one backend `FindingOut`.

---

## Prerequisite concept tracing

```mermaid
flowchart TD
  S["Misconception fired<br/>observed_concept vs suspected_gap"] --> E{"gap == observed?"}
  E -->|yes| N["not_needed<br/>starting point, no trace needed"]
  E -->|no| B["BFS from gap<br/>approved edges only, sorted target IDs"]
  B --> F{"Observed concept reached?"}
  F -->|yes| P["reviewed_path<br/>ordered concept steps"]
  F -->|no| Q["no_reviewed_path<br/>no draft substitution"]
```

Approved-only enforcement lives in `compute_trace()` (`if edge.status != "approved": continue`) and `validate_graph()`, which rejects any `approved` edge missing two distinct reviewer names, a `reviewed_on` ISO date, or a matching row in [`docs/REVIEWS/graph-review-log.md`](docs/REVIEWS/graph-review-log.md).

Current `content/concepts.json` edges:

| From | To | Status |
|---|---|---|
| `F1` | `F2` | `draft` |
| `F2` | `F3` | `draft` |
| `F2` | `F4` | `draft` |
| `F3` | `F5` | `draft` |
| `F4` | `F5` | `draft` |
| `F4` | `F6` | `draft` |

Note that `F2 → F5` is not in the graph (`F2` reaches `F5` via `F3` or `F4`). Today, because zero edges are approved, all traces for `D01`–`D04` and `D06` return `no_reviewed_path` (`"No reviewed prerequisite path is available yet."`), while `D05` (`F1` → `F1`) returns `not_needed` (`"This idea is itself the starting point; no prerequisite trace is needed."`).

---

## Exercise feedback loop

```mermaid
flowchart TD
  A["Finding returned with exercise_id"] --> B["GET /api/v1/exercises/E01<br/>prompt and options only"]
  B --> C["Student selects an option"]
  C --> D["POST attempts with attempt = 1"]
  D --> E{"Correct?"}
  E -->|yes| F["Explanation returned<br/>practice complete"]
  E -->|no| G["Hint returned only<br/>answer withheld"]
  G --> H["Student selects again"]
  H --> I["POST attempts with attempt = 2"]
  I --> J{"Correct?"}
  J -->|yes| F
  J -->|no| K["Explanation and correct_option_id<br/>practice complete"]
```

Attempt counting lives in browser component state; the server validates `attempt` as `Literal[1, 2]` and confirms `option_id` belongs to the exercise. Correct submissions return `explanation` with `correct_option_id: null`.

---

## AI and ML architecture

RootTrace is a deterministic rule engine with an optional, default-off LLM verifier.

### Deterministic engine (default `rules_only`)

Every finding, quote, offset, trace, and exercise link is computed locally in Python from versioned JSON content. With `LLM_ENABLED=false`, there is zero outbound network traffic and identical inputs produce identical outputs.

### Optional Gemini verifier ([`backend/app/verifier/gemini.py`](backend/app/verifier/gemini.py))

When enabled and gated open, `call_gemini_verifier` posts once per diagnosis (with one 1-second retry on `429` or `503`) to:

`https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`

using header `x-goog-api-key`, `temperature: 0`, `maxOutputTokens: 300`, and `responseMimeType: "application/json"`. It only evaluates candidates not already confirmed or negated by rules, cannot introduce new misconception IDs, and every proposed `evidence` quote must pass:

1. Strict Pydantic `extra="forbid"` response parsing (`parse_verifier_response`).
2. `ground_verifier_span`: non-empty, `<= 200` characters, `>= 3` tokens, case-insensitive token-boundary regex match yielding `redacted[start:end] == matched_text`.
3. Clause-level negation screening (`is_negated_in_clause`).

A circuit breaker (`CircuitBreaker`) opens for 120 seconds after 3 consecutive failures, falling back cleanly to `rules_only` with notice `llm_unavailable`.

The verifier gate (`is_verifier_gate_open`) requires `LLM_ENABLED=true`, non-empty `GEMINI_API_KEY` and `GEMINI_MODEL`, **plus** either:

1. the trimmed explanation matches an authored `demo_cases.json` explanation verbatim; or
2. `LLM_ALLOW_REAL_STUDENT_DATA=true`, `APP_ENV != "production"`, and [`docs/PRIVACY.md`](docs/PRIVACY.md) contains `"Verified Gemini Data-Use Terms:"` without `"TODO"`.

Because `docs/PRIVACY.md` currently contains its `TODO`, path 2 is closed. Enabling `LLM_ENABLED=true` on arbitrary typed text returns `llm_skipped`.

### Not implemented & future research

There are no embeddings, vector stores, trained classifiers, second LLM providers, or offline evaluation benchmarks in the MVP. Planned research directions (unimplemented) include educator-labelled datasets, supervised baselines benchmarked against rule precision/recall, and multilingual/paraphrase support.

---

## Educational content model

All educational items live in `content/` as reviewed JSON.

### Concepts (`content/concepts.json`)

| ID | Name |
|---|---|
| `F1` | A fraction as equal parts of a whole |
| `F2` | What the top and bottom numbers count |
| `F3` | Fractions on a number line |
| `F4` | Equivalent fractions |
| `F5` | Comparing fractions |
| `F6` | Adding fractions with different bottom numbers |

### Misconceptions (`content/misconceptions.json`)

| ID | Name | Observed | Suspected gap | Item | Exercise |
|---|---|---|---|---|---|
| `M01` | Bigger bottom number, bigger fraction | `F5` | `F2` | `D01` | `E01` |
| `M02` | Compare the top numbers only | `F5` | `F4` | `D02` | `E02` |
| `M03` | Read a fraction as two separate numbers | `F2` | `F1` | `D03` | `E03` |
| `M04` | Add the tops and add the bottoms | `F6` | `F4` | `D04` | `E04` |
| `M05` | Unequal pieces still make a fraction | `F1` | `F1` | `D05` | `E05` |
| `M06` | Adding the same amount to top and bottom | `F4` | `F2` | `D06` | `E06` |

### Items (`content/items.json`)

| ID | Stem | Correct answer (`check`) | Misconception option | Pedagogical focus |
|---|---|---|---|---|
| `D01` | Which is greater, 1/8 or 1/4? | `B`: `1/4` (`max`) | `A`: `1/8` → `M01` | Inverse relationship between denominator and piece size |
| `D02` | Which is greater, 3/8 or 2/5? | `B`: `2/5` (`max`) | `A`: `3/8` → `M02` | Comparing unlike denominators via `16/40 > 15/40` |
| `D03` | How do you read 3/5? | `A`: `three fifths` (`text`) | `B`: `three and five` → `M03` | Reading a fraction as one number rather than two whole numbers |
| `D04` | What is 1/2 + 1/3? | `B`: `5/6` (`equals 5/6`) | `A`: `2/5` → `M04` | Finding common parts (`3/6 + 2/6`) before adding |
| `D05` | Which picture shows 1/3 shaded? | `A`: Bar A, 3 equal parts, 1 shaded (`visual_fraction 1/3`) | `B`: Bar B, widths `0.2/0.3/0.5` → `M05` | Requiring equal-sized parts to name `1/3` |
| `D06` | Which fraction is equal to 2/3? | `B`: `4/6` (`equals 2/3`) | `A`: `3/4` → `M06` | Multiplicative scaling versus adding `+1` to top and bottom |

### Exercises (`content/exercises.json`)

`E01` *Pizza slices* (`text`), `E02` *Same amount as 1/2* (`equals 1/2`), `E03` *What 3/5 means* (`text`), `E04` *Add with the same bottom number* (`equals 5/6`), `E05` *Equal parts of a bar* (`equals 1/4`, with bar visual), `E06` *What the bottom number tells us* (`text`).

### Content validation rules (`loader.py` & `mathcheck.py`)

- Student-facing copy forbids `"wrong"`, `"mistake"`, and `"you don't understand"`, keeps sentences averaging `<= 15` words (`<= 20` max), and enforces character limits (`hint <= 200`, `explanation <= 400`, `student_message <= 200`, `teacher_note <= 240`).
- Bar visuals allow 2–12 parts, `0 <= shaded <= parts`, and positive `widths` summing to `1.0`.
- Fractions must be unsigned `a/b` with `b != 0` (no mixed numbers or signs).
- `reviewed` content status requires a named reviewer, ISO date, and matching row in [`docs/REVIEWS/content-review-log.md`](docs/REVIEWS/content-review-log.md).

`content/version.json` sets `"content_version": "2026.12-draft"`, echoed in every diagnosis response.

---

## Privacy, safety and data handling

- **Stateless processing:** Explanations stay in process memory for a single request. Nothing is written to disk, a database, a cache, or access logs. Browser state uses React component state only (`localStorage`, `sessionStorage`, and cookies are unused) and clears typed text on navigation or mode switch.
- **No tracking:** Zero third-party analytics, scripts, embeds, or external font loads.
- **PII redaction before analysis:** Regex redaction replaces `email`, `url`, `mobile` (Indian 10-digit with optional `+91`/`0` and digit-boundary guards), `identifier_12` (`XXXX XXXX XXXX` / hyphenated), and `pan` with `[removed]`, while preserving fractions, decimals, dates, and arithmetic products. **Redaction is not anonymisation**: names, schools, and roll numbers cannot be detected reliably, and the UI warns students not to enter them.
- **Safety stop placeholder:** `content/safety/terms.json` currently has `"status": "placeholder"` and `"terms": []`, and `content/safety/message.md` carries placeholder guidance with **no helpline number** until verified by a human safeguarding reviewer.
- **Logging:** JSON lines limited to `level`, `logger`, `request_id`, `message`, `route`, `status`, `latency_ms` (and `provider`, `outcome` when the verifier runs).
- **Rate limits & body cap:** `MAX_BODY_BYTES = 4096` (4 KB); per-IP in-memory sliding windows of `20/60s` (`POST /api/v1/diagnoses`) and `60/60s` (`POST /api/v1/exercises/{id}/attempts`), non-shared across instances and keyed on `request.client.host`.
- **Compliance boundary:** No legal, safeguarding, or DPDP Act 2023 compliance is claimed; real student deployment requires formal legal, parental-consent, and safeguarding review ([`docs/PRIVACY.md`](docs/PRIVACY.md), [`docs/SAFETY.md`](docs/SAFETY.md), [`docs/OPEN_QUESTIONS.md`](docs/OPEN_QUESTIONS.md)).

---

## Project structure

```text
RootTrace/
├── api/
│   └── index.py                 Vercel Python entrypoint exporting ASGI app
├── backend/
│   ├── app/
│   │   ├── api/                 health, items, demo, diagnoses, exercises routers
│   │   ├── content/             models, loader, graph validation
│   │   ├── engine/              pipeline, mathcheck, safety, redaction, language,
│   │   │                        clauses, negation, cues, grounding, aggregate, trace, exercises
│   │   ├── schemas/             Pydantic v2 request/response models (extra="forbid")
│   │   ├── verifier/            Gemini REST client, schema parser, circuit breaker
│   │   ├── main.py              app factory, middleware, rate limiters, router mounting
│   │   ├── config.py            pydantic-settings with production LLM gate
│   │   ├── errors.py            JSON error envelope and exception handlers
│   │   ├── ratelimit.py         per-IP sliding-window limiter
│   │   ├── logging_setup.py     JSON line formatter
│   │   └── static.py            frontend/dist static mount + SPA fallback
│   ├── tests/
│   │   ├── integration/         API suites and D01–D06 matrix tests
│   │   ├── unit/                engine, content loader, config, trace, verifier, Vercel entrypoint
│   │   └── live/                credentialed Gemini test (deselected unless live marker requested)
│   └── pyproject.toml           dependencies, Ruff, Mypy strict, pytest markers
├── content/
│   ├── concepts.json            F1–F6 concepts and six draft edges
│   ├── misconceptions.json      M01–M06 definitions and cues
│   ├── items.json               D01–D06 items, checks, and reasoning options
│   ├── exercises.json           E01–E06 exercises, hints, and explanations
│   ├── demo_cases.json          synthetic demo cases (A–E for D01; D02_A–D06_A)
│   ├── prompts/verifier_v1.txt  system prompt for optional verifier
│   ├── safety/                  placeholder safety terms.json and message.md
│   └── version.json             content version stamp ("2026.12-draft")
├── docs/
│   ├── DECISIONS/               ADRs 0001–0005
│   ├── REVIEWS/                 content-review-log.md and graph-review-log.md
│   ├── PRIVACY.md SAFETY.md CLAIMS.md VERIFICATION.md RUNBOOK.md
│   ├── CHANGELOG.md CHECKLIST.md DEMO.md PITCH.md MODEL_SELECTION.md OPEN_QUESTIONS.md
│   └── FUTURE_PRODUCT_ARCHITECTURE.md
├── frontend/
│   ├── src/
│   │   ├── components/          layout, QuestionCard, ResultPanel, StepStrip, ExercisePanel, visuals
│   │   ├── routes/              LandingPage, QuestionsPage, QuestionDetailPage, AboutPage, PrivacyPage
│   │   └── lib/                 api client, TypeScript types, highlight validator, copy constants
│   ├── tests/                   Vitest + React Testing Library unit tests
│   ├── e2e/                     Playwright E1–E10 + axe-core scans
│   ├── vite.config.ts           dev proxy to 127.0.0.1:8000 and Vitest config
│   └── playwright.config.ts     launches local server on 127.0.0.1:8010 unless skipped
├── scripts/
│   ├── check_claims.py          claims-vocabulary and accuracy-percentage check
│   ├── dev.sh                   POSIX dev launcher (uvicorn :8000 + Vite)
│   ├── smoke.sh                 HTTP smoke check against deployed/running base URL
│   └── status.py                content and edge status printer
├── .github/workflows/ci.yml     CI jobs: backend, frontend, claims
├── Dockerfile                   two-stage build (node:22-alpine -> python:3.12-slim, port 7860)
├── vercel.json                  Vercel build command, function includeFiles, and rewrites
└── requirements.txt             deploy-time Python runtime dependencies
```

---

## Installation and local development

### Prerequisites

- **Git**
- **Python 3.12+** (tested locally on Python 3.13; CI targets Python 3.12)
- **Node.js 22** (CI runs Node 22; Vite build + Vitest also ran cleanly on newer local Node) and **npm**
- **Docker** (optional, for container builds)

### Clone and install dependencies

```bash
git clone https://github.com/anuawate565-Ani/RootTrace.git
cd RootTrace
python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install backend editable + dev tools and frontend packages:

```bash
pip install -e "backend[dev]"
npm --prefix frontend ci
```

Optional `.env` file (`Settings` works with defaults if `.env` is absent):

```powershell
# Windows PowerShell (Copy-Item)
Copy-Item .env.example .env
```

```bash
# macOS / Linux
cp .env.example .env
```

### Path A — Integrated single origin (required when running FastAPI directly)

`frontend/dist` must be built before launching Uvicorn alone; otherwise FastAPI serves a fallback `"Frontend build not found."` HTML page.

```bash
npm --prefix frontend run build
```

Windows PowerShell:

```powershell
.\.venv\Scripts\python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 7860
```

macOS / Linux:

```bash
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 7860
```

Open <http://127.0.0.1:7860>.

### Path B — Split development (Vite dev server + Uvicorn reload)

`frontend/vite.config.ts` proxies `/api` to `http://127.0.0.1:8000`:

```powershell
# Terminal 1 (Windows PowerShell)
.\.venv\Scripts\python -m uvicorn backend.app.main:app --reload --port 8000

# Terminal 2
npm --prefix frontend run dev
```

On POSIX shells, `bash scripts/dev.sh` starts both processes together.

### Docker path

```bash
docker build -t roottrace .
docker run -p 7860:7860 roottrace
```

[`Dockerfile`](Dockerfile) builds `frontend/dist` in `node:22-alpine`, installs `/app/backend` into `python:3.12-slim`, copies `backend/app`, `content`, and `docs/REVIEWS` (note `backend/pyproject.toml` runtime deps are installed via `/app/backend`), sets `APP_ENV=demo`, and serves Uvicorn on `0.0.0.0:7860`. Docker Desktop was unavailable on the local development machine, so container build and `scripts/smoke.sh` remain unverified locally.

---

## Environment variables

Loaded by `Settings` in [`backend/app/config.py`](backend/app/config.py) via `pydantic-settings`:

| Variable | Purpose | Default | Required | Safe demo value |
|---|---|---|---|---|
| `APP_ENV` | `development`, `demo`, or `production` (`production` forbids `LLM_ALLOW_REAL_STUDENT_DATA=true`) | `development` | No | `demo` |
| `APP_VERSION` | App version string on `/api/v1/health` | `0.1.0` | No | `0.1.0` |
| `LOG_LEVEL` | Python logging level | `INFO` | No | `INFO` |
| `CONTENT_VERSION` | Overrides `content/version.json` | read from `version.json` | No | `2026.12-draft` |
| `LLM_ENABLED` | Enables optional Gemini verifier | `false` | No | `false` |
| `LLM_ALLOW_REAL_STUDENT_DATA` | Allows non-demo text if privacy terms verified | `false` | No | `false` |
| `LLM_TIMEOUT_S` | Verifier HTTP timeout (seconds) | `8.0` | No | `8.0` |
| `GEMINI_API_KEY` | Server-only API key | `None` (unset) | Only if `LLM_ENABLED=true` | *(unset)* |
| `GEMINI_MODEL` | Gemini model ID (empty disables verifier calls) | `""` | Only if `LLM_ENABLED=true` | `gemini-2.5-flash` (when testing) |
| `FRONTEND_DIST_DIR` | Override path to built UI (`frontend/dist`) | `frontend/dist` | No | `frontend/dist` |
| `CONTENT_DIR` | Override path to `content/` | `content` | No | `content` |
| `REVIEWS_DIR` | Override path to `docs/REVIEWS/` | `docs/REVIEWS` | No | `docs/REVIEWS` |

Recommended safe hackathon demo settings:

```env
APP_ENV=demo
LLM_ENABLED=false
LLM_ALLOW_REAL_STUDENT_DATA=false
```

---

## API reference

Base prefix: `/api/v1`. All schemas use Pydantic `extra="forbid"`. OpenAPI/Swagger endpoints (`docs_url`, `redoc_url`, `openapi_url`) are disabled (`None`).

### Error envelope

```json
{
  "error": {
    "code": "validation_failed",
    "message": "Request validation failed.",
    "request_id": "9f1c0e4a-2b7d-4c31-9a58-0d3e6b1f7a20"
  }
}
```

| HTTP status | Code | Cause |
|---|---|---|
| `404` | `not_found` | Unknown `/api/*` route or unknown exercise ID |
| `413` | `payload_too_large` | Request body exceeds 4 KB (`4096` bytes) |
| `422` | `validation_failed` | Invalid JSON/schema or unknown item/option/reasoning ID |
| `429` | `rate_limited` | In-memory per-IP rate limit reached |
| `500` | `internal_error` | Unhandled server exception |

### `GET /api/v1/health`

```json
{
  "status": "ok",
  "version": "0.1.0",
  "content_version": "2026.12-draft",
  "counts": { "concepts": 6, "misconceptions": 6, "items": 6, "exercises": 6 },
  "edges": { "approved": 0, "draft": 6, "rejected": 0 },
  "llm": { "enabled": false, "configured": false, "real_student_data_allowed": false },
  "measurement": { "accuracy": "not measured" }
}
```

(`"configured"` becomes `true` only when both `GEMINI_API_KEY` and `GEMINI_MODEL` are non-empty.)

### `GET /api/v1/items`

Returns all six items (`id`, `stem`, optional `visual`, `options`, `reasoning_options`, `status`). Deliberately omits `check`, `maps_to`, and `kind` so answer keys and diagnosis rules stay server-side.

### `GET /api/v1/demo-cases`

Returns public (`test_only: false`) synthetic demo payloads (`A`, `B`, `C` for `D01` and `D02_A`–`D06_A`).

### `POST /api/v1/diagnoses`

Rate-limited to 20 requests/60s per IP. Schema (`DiagnosisIn`): `item_id` (required `str`), `option_id` (required `str`), `explanation` (optional `str | None = None`, max 500 trimmed chars), `reasoning_option_id` (optional `str | None = None`).

Example Case A request:

```json
{
  "item_id": "D01",
  "option_id": "A",
  "explanation": "1/8 is greater because 8 is greater than 4."
}
```

Abridged `200` response:

```json
{
  "content_version": "2026.12-draft",
  "correctness": { "is_correct": false, "correct_option_id": "B" },
  "explanation": {
    "status": "analysed",
    "text": "1/8 is greater because 8 is greater than 4.",
    "redactions": [],
    "highlights": [
      { "start": 23, "end": 42, "misconception_id": "M01", "source": "rule" }
    ]
  },
  "findings": [
    {
      "misconception_id": "M01",
      "name": "Bigger bottom number, bigger fraction",
      "student_message": "Your explanation suggests that a bigger bottom number makes a fraction bigger. Let us check what the bottom number counts.",
      "strength": "choice_and_explanation",
      "strength_label": "Seen in your answer and your explanation",
      "quote": "8 is greater than 4",
      "span": { "start": 23, "end": 42 },
      "idea_to_practise": { "concept_id": "F2", "name": "What the top and bottom numbers count" },
      "trace": { "status": "no_reviewed_path", "message": "No reviewed prerequisite path is available yet.", "steps": [] },
      "exercise_id": "E01"
    }
  ],
  "pattern_checks": [],
  "not_confirmed": [],
  "notices": [],
  "safety_message": null,
  "mode": "rules_only"
}
```

### `GET /api/v1/exercises/{exercise_id}`

Returns `{id, title, prompt, visual, options, content_version, status}` without `check`, `hint`, or `explanation`.

### `POST /api/v1/exercises/{exercise_id}/attempts`

Rate-limited to 60 requests/60s per IP. Takes `{option_id, attempt}` (`attempt` must be `1` or `2`). Wrong attempt `1` returns `hint` only; wrong attempt `2` returns `explanation` and `correct_option_id`; correct attempts return `explanation`.

### `GET /{path}`

Serves static assets under `frontend/dist` or falls back to `index.html` for React Router routes while blocking path traversal outside `dist`.

### cURL examples

```bash
curl -s http://127.0.0.1:7860/api/v1/health
```

```bash
curl -s -X POST http://127.0.0.1:7860/api/v1/diagnoses \
  -H "Content-Type: application/json" \
  -d '{"item_id":"D01","option_id":"A","explanation":"1/8 is greater because 8 is greater than 4."}'
```

```bash
curl -s -X POST http://127.0.0.1:7860/api/v1/exercises/E01/attempts \
  -H "Content-Type: application/json" \
  -d '{"option_id":"B","attempt":1}'
```

---

## Testing and quality gates

### Backend commands (Windows PowerShell)

```powershell
.\.venv\Scripts\ruff check backend api
.\.venv\Scripts\ruff format --check backend api
.\.venv\Scripts\mypy --config-file backend/pyproject.toml backend/app api
.\.venv\Scripts\pytest -c backend/pyproject.toml backend/tests -m "not live" -q
.\.venv\Scripts\python scripts/check_claims.py
.\.venv\Scripts\python scripts/status.py
```

(`-m "not live"` skips the single credentialed Gemini test in `backend/tests/live/`.)

### Frontend commands

```bash
npm --prefix frontend run lint
npm --prefix frontend run typecheck
npm --prefix frontend run test
npm --prefix frontend run build
```

### End-to-end Playwright + axe-core (`E1`–`E10`)

Build `frontend/dist` first (`npm --prefix frontend run build`). On Windows:

```powershell
Set-Location frontend
npx playwright test --config=playwright.config.ts
```

Notice `frontend/playwright.config.ts` spawns `.venv\Scripts\python -m uvicorn ... --port 8010` when `PLAYWRIGHT_SKIP_WEBSERVER` is unset. On macOS/Linux, start `uvicorn backend.app.main:app --host 127.0.0.1 --port 8010` separately with `LLM_ENABLED=false` and `APP_ENV=demo`, then run Playwright with `PLAYWRIGHT_SKIP_WEBSERVER=1`.

### Latest reported local verification results

The figures below are the **latest reported local verification results** recorded at commit [`e48663c`](https://github.com/anuawate565-Ani/RootTrace/commit/e48663c5c89d7be173e56986bb036abc7ea5f563) (2026-12-19) — not a standing guarantee for other environments; re-run locally before relying on them:

- **Backend pytest (`-m "not live"`):** `87 passed, 1 deselected` (`-m live`)
- **Frontend Vitest (`vitest run`):** `11 passed` across `5` test files
- **Playwright E2E + axe-core (`E1`–`E10`):** `10 passed`
- **Backend Ruff (`check` & `format --check`):** passed (`58` files)
- **Backend Mypy (`strict`):** passed across `40` source files
- **Frontend lint (`eslint .`) & typecheck (`tsc --noEmit`):** passed (latest full frontend lint/typecheck/build run recorded at commit [`f524f8d`](https://github.com/anuawate565-Ani/RootTrace/commit/f524f8dc1a105a4fb4c04861e9f076c449030f64); frontend code did not change in `e48663c`)
- **Claims check (`scripts/check_claims.py`):** freshly re-verified and passed after updating this `README.md`

### CI (`.github/workflows/ci.yml`)

GitHub Actions runs three jobs on push to `main` and pull requests: `backend` (Python 3.12: Ruff, Mypy, pytest), `frontend` (Node 22: lint, typecheck, Vitest, Vite build), and `claims` (`python scripts/check_claims.py`). Playwright E2E and Docker build are not currently in CI.

---

## Deployment

Deployment configuration exists for Docker and Vercel, **no live URL has been verified**, and neither has been tested end-to-end in a hosted environment yet.

- **Docker / Hugging Face Spaces:** Root metadata targets Hugging Face Spaces Docker SDK (`app_port: 7860`). Build and run `Dockerfile`.
- **Vercel ([`vercel.json`](vercel.json) + [`api/index.py`](api/index.py)):**
  - `buildCommand`: `npm --prefix frontend ci && npm --prefix frontend run build` (`outputDirectory`: `frontend/dist`)
  - Bundles `{content,docs/REVIEWS}/**` into `api/index.py` using `requirements.txt`
  - Rewrites `/api/:path*` → `/api/index.py` and non-API/non-asset paths → `/index.html`

### Deployment caveats

- `api/index.py` exports the FastAPI ASGI `app`, paired with `vercel.json`'s `functions` config. First live Vercel deployment is required to verify runtime handling cleanly.
- In-memory rate limits and the verifier circuit breaker reset on cold starts and are not shared across serverless instances.
- Set `APP_ENV=demo`, `LLM_ENABLED=false`, and `LLM_ALLOW_REAL_STUDENT_DATA=false` on the host unless keys and verified terms are explicitly configured.

### Post-deploy smoke test

```bash
bash scripts/smoke.sh https://your-deployment
```

---

## Current limitations

- **Scope & content status:** Six synthetic items (`D01`–`D06`) on fractions only; all items, misconceptions, exercises, and edges remain `draft` (unreviewed by teachers); English free text only (`<= 500` chars), Devanagari skipped with `not_analysed_language`.
- **Rule & negation boundaries:** Three cue patterns per misconception; paraphrases outside authored patterns are missed; negation screening is clause-scoped (cross-clause negation is not linked); verifier spans (when enabled) require `>= 3` tokens and at most one provider call.
- **Prerequisite graph:** Zero approved edges and no `F2 → F5` edge, so `D01`–`D04` and `D06` show `"No reviewed prerequisite path is available yet."`
- **Verifier gate:** Disabled by default (`LLM_ENABLED=false`), and the real-data branch stays closed while [`docs/PRIVACY.md`](docs/PRIVACY.md) retains its `TODO`.
- **Safety placeholder:** `content/safety/terms.json` has an empty `terms` array and `content/safety/message.md` has no verified helpline number.
- **Stateless product limits:** No accounts, teacher dashboards, persistence, or verified attempt sequence across requests; in-memory per-IP limits; no OpenAPI UI; accuracy is not measured; Docker build and live deployment remain unverified.

---

## Roadmap

Future phases are design goals, not shipped features:

1. **Phase 1 — Working hackathon MVP *(current)*:** Six items, deterministic diagnosis, grounded quotes, two-attempt exercises, privacy/safety guards, accessible React UI.
2. **Phase 2 — Educational review:** Human teacher review in `docs/REVIEWS/content-review-log.md`, two-reviewer edge approvals in `docs/REVIEWS/graph-review-log.md` (including `F2 → F5`), and safeguarding review of `content/safety/`.
3. **Phase 3 — Expanded maths coverage:** Additional fraction and ratio concepts, broader cue coverage, and richer language handling.
4. **Phase 4 — Offline evaluation:** Labelled synthetic and consented pilot sets to measure precision/recall honestly before quoting any accuracy metrics.
5. **Phase 5 — Role-based product architecture:** Optional future student/teacher portal architecture documented separately in [`docs/FUTURE_PRODUCT_ARCHITECTURE.md`](docs/FUTURE_PRODUCT_ARCHITECTURE.md).

---

## Contributing

1. Fork and branch from `main` (`feat/...`, `fix/...`, `docs/...`, `content/...`).
2. Follow project checks: Python 3.12+, Ruff (`line-length = 100`, `E,F,I,UP,B,SIM`), Mypy `strict`, TypeScript `strict`.
3. Keep PRs focused, document what was tested, and never commit `.env` or secrets.
4. Never set item/misconception/exercise `status` to `"reviewed"` or edge `status` to `"approved"` without a named reviewer, ISO date, and matching log entry in `docs/REVIEWS/` (startup rejects mismatches).
5. Run `python scripts/check_claims.py` after copy changes and `pytest` after content changes.

---

## License

**No `LICENSE` file exists in the repository.** Reuse terms are unspecified; default copyright applies until a license is added.

---

## Acknowledgements

Built with FastAPI, Pydantic, Pydantic Settings, httpx, React, React Router, Vite, Tailwind CSS, TypeScript, pytest, Ruff, Mypy, Vitest, React Testing Library, Playwright, and axe-core. Optional verifier integration targets Google's Gemini REST API.

---

## Full Platform Edition (Classes 5–8, Persistent Accounts & 3D Visual Lab)

In addition to preserving every stateless legacy `/api/v1/*` MVP route (`D01`–`D06`), RootTrace includes a persistent learning platform built with **SQLAlchemy 2.0 + Alembic** (`26` tables, PostgreSQL-ready, local SQLite default), **Three.js 3D + accessible 2D SVG math visualizers**, **Student Hub**, **Teacher Hub**, **Admin Console**, **Concept Map**, **EN/HI/MR UI localization**, and **optional Web Speech API voice input**:

- **Expanded Classes 5–8 catalog (`content/catalog/catalog.json` + legacy `content/*.json`):** `26` draft topics, `25` concepts, `19` draft prerequisite edges (`0` approved by default), `22` misconception patterns, `22` practice exercises, and `55` curated questions (`D01`–`D06` + `49` multi-topic items). All content stays marked `draft` / `draft_awaiting_review`.
- **Database & migrations:** Configure `DATABASE_URL=postgresql+psycopg://...` for PostgreSQL (or use the local default `sqlite:///./data/roottrace.db`). Run from the **repository root**:
  ```powershell
  .\.venv\Scripts\alembic.exe -c backend/alembic.ini upgrade head
  ```
  Migrations: `cbd677cbccb5_initial_platform_schema.py` (`24` tables) and `c93ddbdc31ba_add_teacher_invites_rate_limit_buckets_.py` (`teacher_invites`, `rate_limit_buckets`, `pending`/`declined` class memberships — `26` tables total).
- **Verified Windows PowerShell local setup (run from the repository root):**
  ```powershell
  # 1. Create/activate virtual environment (if not already present) and install backend deps
  python -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -e "backend[dev]"

  # 2. Install frontend dependencies
  npm --prefix frontend ci

  # 3. Apply database migrations (optional for dev; auto-creates local SQLite when AUTO_CREATE_SCHEMA=true)
  .\.venv\Scripts\alembic.exe -c backend/alembic.ini upgrade head

  # 4a. Development mode (starts FastAPI on :8000 and Vite on :5173 with /api proxy)
  .\scripts\dev.ps1

  # 4b. Production-like single-origin local mode (port 7860)
  npm run build
  .\.venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 7860
  ```
  - **Dev URLs:** Frontend `http://127.0.0.1:5173` (proxies `/api` to backend `http://127.0.0.1:8000`).
  - **Root convenience scripts (`package.json`):** `npm run dev`, `npm run build`, `npm run lint`, `npm run typecheck`, `npm run test`, `npm run test:e2e` (run `playwright` with backend running on `127.0.0.1:8010`).
  - **Single-origin container (`:7860`):** `docker build -t roottrace .` then `docker run -p 7860:7860 -e APP_ENV=demo -e LLM_ENABLED=false roottrace`.
  - **Vercel hosting note:** Always set `DATABASE_URL` to managed PostgreSQL (or ephemeral `sqlite:////tmp/roottrace.db` for non-persistent demos) because Vercel's app root is read-only; set `AUTH_SECRET_KEY` (`>= 16` chars) when `APP_ENV=production` and keep `LLM_ENABLED=false`.
- **Synthetic demo accounts (local/non-production only when `SEED_DEMO_DATA=true`):**
  - Student Demo: `student.demo@roottrace.local` / `StudentDemo!2026`
  - Teacher Demo: `teacher.demo@roottrace.local` / `TeacherDemo!2026`
  - Admin Demo: `admin.demo@roottrace.local` / `AdminDemo!2026`
- **Security & governance:**
  - Public teacher self-registration is closed (`403 teacher_invite_required`); admins issue single-use SHA-256-hashed invite codes from the **Admin Console** tab (`/teacher`). Admin registration is blocked (`422`).
  - Email-based student enrollment creates a `pending` invitation requiring explicit student acceptance before the teacher can view student attempts or redacted explanations.
  - Cookie-authenticated mutations enforce `Origin`/`Referer` verification and double-submit `rt_csrf` / `X-CSRF-Token` headers.
  - Shared `DatabaseRateLimiter` (`rate_limit_buckets`) enforces NAT-friendly per-account/per-user and per-IP limits.
  - Responses include `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Cache-Control: no-store` on `/api/`.
  - Prerequisite edge approval requires two distinct authenticated user IDs plus a rationale (`>= 8` chars).
- **Routes (UI):** `/`, `/questions`, `/questions/:itemId` (legacy stateless MVP), `/visuals`, `/concepts` (includes interactive SVG map + **"List view (accessible)"** toggle), `/auth`, `/student`, `/solve/:code` (DB-backed when signed in as student, with separated submitted explanation vs suggested solution + **Latest saved attempt** reload card; unpersisted when anonymous), `/teacher` (includes `attempt_id`/timestamp metadata, optional **"Latest attempt per student & question only"** filter, and Admin Console tab for `admin` users), `/settings`, `/about`, `/privacy`.
- **API groups (`/api/v1`):** legacy stateless `/health`, `/items`, `/demo-cases`, `/diagnoses`, `/exercises/*`; platform `/auth/*`, `/admin/*`, `/catalog/*` (includes `GET /catalog/questions/{code}/latest-attempt`), `/student/*`, `/teacher/*`, `/reports/*`, `/platform/verifier-status`.
- **Latest verified checks (2026-12-26):** Ruff (`78` files) · Mypy strict (`55` files) · Pytest (`96 passed, 1 deselected`) · Claims check passed · ESLint & TypeScript clean · Vitest (`25 passed`, `9` files) · Vite build clean (`index` `142.77 kB`) · `npm audit` (`0 vulnerabilities`) · Playwright `npm run test:e2e` (`16 passed`, `E1`–`E10`, `P1`–`P6`, zero serious/critical Axe violations) · Alembic round-trip (`5/5 RC=0`) · PostgreSQL static DDL (`26/26`) · Static security scan (`[]`) · Prior unchanged Docker build & live smoke test (`200`, `uid=100(appuser)`). See [`TEST_RESULTS.md`](TEST_RESULTS.md) for exact commands and caveats (live PostgreSQL runtime, hosted Vercel deployment, live Gemini API, physical microphone/browser speech recognition, and human safeguarding/educator reviews remain external gates).

---

**Repository:** <https://github.com/anuawate565-Ani/RootTrace>
**Docs:** [`docs/PRIVACY.md`](docs/PRIVACY.md) · [`docs/SAFETY.md`](docs/SAFETY.md) · [`docs/CLAIMS.md`](docs/CLAIMS.md) · [`docs/VERIFICATION.md`](docs/VERIFICATION.md) · [`docs/RUNBOOK.md`](docs/RUNBOOK.md) · [`docs/DECISIONS/`](docs/DECISIONS)
