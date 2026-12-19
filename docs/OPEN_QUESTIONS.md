# RootTrace — Open Questions & External Dependencies

All items below correspond to Section 15 (External dependencies) and Section 2.7 (Consent) of the Master Implementation Prompt. They do not block engineering milestones M0–M10; they are stubbed where required and tracked here until resolved by the appropriate human owner.

| ID | Dependency / Question | Owner | Status | Notes / Impact |
|---|---|---|---|---|
| OQ-01 | Mathematics content review of `M01`–`M06`, `D01`–`D06`, `E01`–`E06`, and concepts `F1`–`F6` by a qualified teacher, recorded in `docs/REVIEWS/content-review-log.md` | product owner | open | All content remains `draft` and labelled *"Draft: not yet reviewed by a teacher."* until reviewed. |
| OQ-02 | Prerequisite graph edge approval by two named human reviewers, recorded in `docs/REVIEWS/graph-review-log.md` | product owner | open | All edges remain `draft`; trace returns `no_reviewed_path` until edges are approved. |
| OQ-03 | Safeguarding review of `content/safety/terms.json` and `content/safety/message.md`, including insertion of a verified regional helpline number | product owner | open | Placeholder terms/message used in MVP; agents must never invent helpline numbers. |
| OQ-04 | Legal and privacy review under India's Digital Personal Data Protection (DPDP) Act, 2023 (verifiable parental consent for under-18 users, school arrangements) | product owner | open | MVP has no student onboarding, accounts, or consent checkboxes; no compliance is claimed. |
| OQ-05 | Verification of Gemini API data-use terms, endpoint, model ID, and privacy documentation in `docs/PRIVACY.md` and `docs/VERIFICATION.md` | product owner | open | Required before `LLM_ALLOW_REAL_STUDENT_DATA=true` can ever be used (always refused in `production`). |
| OQ-06 | Hosting account, environment variables, and secrets provisioning on Hugging Face Spaces | product owner | open | Must be provisioned by a human; no public deployment claimed without a verified URL. |
| OQ-07 | Confirmation of Antigravity IDE model-selector options (`Hydrogen`, `Neon`, `Carbon`) if needed | product owner | open | Informational only (`docs/MODEL_SELECTION.md`); never referenced in code or config. |
| OQ-08 | Hackathon timeline and submission format | product owner | open | Milestones M0–M10 are sequenced by dependency, not time-boxed. |
