# ADR-0004: Approved-Only Prerequisite Graph Governance

**Status:** Accepted  
**Date:** 2026-12-19

## Context

RootTrace maps each misconception (`M01`–`M06`) from an observed concept (`F1`–`F6`) to a suspected prerequisite gap. Unreviewed pedagogical links must not be presented to students as established learning paths.

## Decision

1. **Approved Edges Only:** Diagnosis, prerequisite tracing, UI display, and health edge counts use only edges with `status: "approved"`. Edges marked `draft` or `rejected` are ignored everywhere.
2. **Initial State:** All initial prerequisite edges (`F1→F2`, `F2→F3`, `F2→F4`, `F3→F5`, `F4→F5`, `F4→F6`) start as `draft` with empty `reviewers` and rationale `"draft rationale, not reviewed."`.
3. **Dual-Reviewer & Log Enforcement:** An `approved` edge requires at least two distinct named reviewers (`{name, role}`), a `reviewed_on` ISO date, and a matching entry in `docs/REVIEWS/graph-review-log.md`. Startup fails on cycles, unknown concept endpoints, or invalid `approved` metadata; CI verifies JSON edges against `docs/REVIEWS/graph-review-log.md`.
4. **Deterministic BFS Trace:**
   - If suspected gap `G == O` (observed concept), return `not_needed` (*"This idea is itself the starting point; no prerequisite trace is needed."*).
   - Otherwise, run BFS from `G` over `approved` edges visiting dependents in ascending concept ID order.
   - If `O` is not reached, return `no_reviewed_path` (*"No reviewed prerequisite path is available yet."*) and never substitute a draft path.
5. **No Side Effects:** Trace results never alter correctness, findings, pattern checks, or exercise selection.

## Consequences

- Under default initial content, `Case A` (`M01`: `F2 → F5`) returns `no_reviewed_path` until human reviewers approve the required edges.
- Agents never set `status` to `"reviewed"` or `"approved"` and never fill reviewer fields.
