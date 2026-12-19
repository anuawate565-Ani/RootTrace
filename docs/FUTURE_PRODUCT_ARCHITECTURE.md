# RootTrace — Future Product Architecture & Roadmap

> [!IMPORTANT]
> **Documentation-Only Scope Boundary**  
> This document records the approved **future** multi-user product direction for RootTrace.  
> **None** of the persistence, authentication, user accounts, student tracking, analytics, or teacher/student portals described here are implemented in the current **M1–M10 MVP**. The current MVP remains strictly stateless (zero database, zero ORM, zero accounts, zero cookies, zero persistent student data).

---

## 1. Future Product Vision & Primary Users

RootTrace's future multi-user platform serves **two primary user roles** through separate, role-scoped experiences:

1. **Students (Classes 5–8)** — **Student Portal**
   - Practise fraction and prerequisite items (including teacher-assigned sets).
   - Receive deterministic answer checking and **evidence-supported feedback** that quotes exact supporting words from their explanation.
   - Complete targeted corrective exercises with multi-attempt hints and explanations.
   - Track personal learning progress over time once verifiable consent and institutional authorization are in place.

2. **Teachers** — **Teacher Portal**
   - View **class-level misconception trends** across assigned classes to plan instruction.
   - View **authorized individual student insights** (attempts, quoted evidence-supported findings, and exercise completion) strictly scoped to students enrolled in classes that the teacher is authorized to teach and for whom valid consent exists.

---

## 2. Core Epistemic & Pedagogical Rules (Preserved)

All diagnostic guardrails from the RootTrace MVP carry forward unchanged into the persistent multi-user product:

- **Tentative pattern checks vs. confirmed findings:** An incorrect option choice without supporting written evidence produces only a **tentative pattern check** (*"Your answer matches a common idea. Explain your thinking to check it."*). **Tentative pattern checks must never be stored as confirmed misconceptions and must never be presented to teachers or students as confirmed misconception findings.**
- **Evidence-supported findings only:** Only findings backed by exact grounded spans in the student's redacted explanation (passing clause-level masked negation) may be recorded in `evidence_supported_findings`.
- **Approved-only prerequisite graph:** Prerequisite traces continue to traverse only edges approved by at least two named human reviewers.
- **No fabricated accuracy or mastery claims:** No diagnostic accuracy percentage or learning-gain claim may be displayed without an independently labelled evaluation dataset.

---

## 3. Proposed Future System Architecture

| Layer | Proposed Technology | Notes |
|---|---|---|
| **Frontend** | React, TypeScript (strict), Vite, Tailwind CSS, React Router | Separate Student Portal and Teacher Portal route trees sharing the dark-navy design system. |
| **Backend API** | FastAPI, Pydantic v2, `pydantic-settings` | Preserves the deterministic diagnostic engine (`mathcheck`, `safety`, `redaction`, `language`, `clauses`, `negation`, `cues`, `grounding`, `trace`, `exercises`). |
| **Database** | PostgreSQL | Relational storage for institutional structure, assignments, attempts, evidence-supported findings, exercises, and consent records. |
| **Authentication** | OIDC-compatible authentication | Standards-based OpenID Connect (e.g., school/district SSO or compliant identity provider); no plaintext passwords stored in application tables. |
| **Authorization** | RBAC + Resource-Level Authorization | Role-based access control (`student`, `teacher`, `school_admin`) combined with row-level ownership/membership checks (`school_id`, `class_id`, `student_membership_id`). |
| **Optional Verifier** | Gemini REST verifier (gated, opt-in) | Subject to explicit provider data-use terms review, redaction before call, and strict grounding. |

---

## 4. Proposed Core Data Entities

The future PostgreSQL schema centers on nine core entities:

1. **`schools`**
   - `id`, `name`, `region`, `status`, `created_at`
   - Represents an onboarded educational institution with explicit data-processing authorization.
2. **`classes`**
   - `id`, `school_id` (FK → `schools.id`), `name`, `grade_level` (5–8), `academic_year`, `created_at`
   - Scopes rosters, assignments, and aggregated class trends.
3. **`teacher_memberships`**
   - `id`, `user_id` (OIDC subject ref), `school_id` (FK), `class_id` (FK → `classes.id`), `status` (`active | revoked`), `granted_by`, `created_at`
   - Authorizes a specific teacher to view trends and individual student insights for a specific class only.
4. **`student_memberships`**
   - `id`, `user_id` (OIDC subject ref), `school_id` (FK), `class_id` (FK → `classes.id`), `status` (`active | withdrawn`), `enrolled_at`
   - Links a student account to a class without exposing cross-class or cross-school peers.
5. **`assignments`**
   - `id`, `class_id` (FK → `classes.id`), `created_by_teacher_id` (FK → `teacher_memberships.id`), `title`, `item_ids`, `due_at`, `created_at`
   - Defines teacher-assigned practice sets.
6. **`attempts`**
   - `id`, `student_membership_id` (FK → `student_memberships.id`), `assignment_id` (nullable FK → `assignments.id`), `item_id`, `selected_option_id`, `is_correct`, `explanation_status` (`not_provided | analysed | not_analysed_language | safety_stop`), `redacted_explanation` (nullable; **never** populated on `safety_stop`), `redaction_categories`, `created_at`
   - Records individual item submissions. Choice-only pattern checks are not persisted as confirmed misconceptions.
7. **`evidence_supported_findings`**
   - `id`, `attempt_id` (FK → `attempts.id`), `misconception_id`, `strength` (`choice_and_explanation | explanation_only`), `quote`, `span_start`, `span_end`, `source` (`rule | verifier`), `suspected_gap_concept_id`, `trace_status` (`reviewed_path | no_reviewed_path | not_needed`), `created_at`
   - Stores only confirmed, exact-quote-grounded misconception findings.
8. **`exercises`**
   - `id` (e.g., `E01`–`E06` and future reviewed exercises), `misconception_id`, `attempt_record` / completion link (`student_membership_id`, `finding_id`, `attempt_number` `1 | 2`, `selected_option_id`, `is_correct`, `completed_at`)
   - Tracks corrective exercise practice tied to an evidence-supported finding.
9. **`consent_records`**
   - `id`, `student_membership_id` (FK → `student_memberships.id`), `school_id` (FK), `consent_type` (`verifiable_parental_consent | school_authorization`), `guardian_or_authority_ref`, `policy_version`, `status` (`granted | withdrawn | expired`), `granted_at`, `withdrawn_at`
   - Gates all persistent processing and teacher visibility of student attempts and findings.

---

## 5. Access-Control Matrix (RBAC + Resource-Level Authorization)

Every API endpoint and SQL query must enforce both **role** and **resource membership** (deny by default):

| Resource | Student (Self) | Student (Other) | Teacher (Assigned Class) | Teacher (Other Class / Same School) | School Admin (Own School) | Cross-School User |
|---|---|---|---|---|---|---|
| `schools` (own metadata) | Read (limited) | Deny | Read | Read | Read / Update | Deny |
| `classes` | Read (enrolled only) | Deny | Read (assigned only) | Deny | Create / Read / Update | Deny |
| `teacher_memberships` | Deny | Deny | Read (self) | Deny | Create / Read / Revoke | Deny |
| `student_memberships` | Read (self) | Deny | Read (assigned class only) | Deny | Create / Read / Withdraw | Deny |
| `assignments` | Read (enrolled class) | Deny | Create / Read / Update (assigned class) | Deny | Read | Deny |
| `attempts` (own vs. student) | Create / Read (self) | Deny | Read (assigned class + active consent) | Deny | Deny (unless explicit audit policy) | Deny |
| `evidence_supported_findings` | Read (self) | Deny | Read (assigned class + active consent) | Deny | Aggregated counts only | Deny |
| Class-level misconception trends | Deny | Deny | Read (assigned class, min-cohort threshold) | Deny | Read (school-wide aggregates) | Deny |
| `exercises` (completions) | Create / Read (self) | Deny | Read (assigned class + active consent) | Deny | Deny | Deny |
| `consent_records` | Read (self status) | Deny | Read status flag only (`active` boolean) | Deny | Create / Read / Withdraw | Deny |
| Approved prerequisite graph | Read | Read | Read | Read | Read | Read |

---

## 6. Privacy, Safety, Consent, Retention & DPDP Act (2023) Requirements

1. **Indian Digital Personal Data Protection (DPDP) Act, 2023 Compliance (Legal Review Required)**
   - Under the DPDP Act, 2023, individuals under 18 are treated as children, requiring **verifiable parental consent** prior to processing personal data and prohibiting tracking, behavioural monitoring, or targeted advertising directed at children.
   - **Blocking requirement before any real-student rollout:** External legal counsel must review and approve the verifiable parental consent workflow, school data-processing agreements, privacy notices (in English and applicable regional languages), and grievance redressal mechanism.
2. **School Authorization**
   - A school must be onboarded with verified institutional authorization before `classes`, `teacher_memberships`, or `student_memberships` become active.
   - Teachers gain access to class trends and student insights **only** through explicit `teacher_memberships` granted by an authorized school administrator, not via self-serve class codes alone.
3. **Data Minimization**
   - Store only OIDC subject references and minimal institutional identifiers needed for class membership; avoid storing unnecessary demographic fields (e.g., date of birth, home address, personal phone numbers).
   - Run PII redaction **before** persisting `redacted_explanation` or invoking any external verifier.
   - **Safety stop invariant:** If a safety-stop term matches, **zero** explanation text, matched terms, correctness, or findings may be persisted; log only an anonymous operational event (`request_id`, `route`, `status`, `latency_ms`) and return the safeguarding message immediately.
4. **Retention & Deletion**
   - Enforce bounded retention (e.g., academic-year or term expiry) with automated scheduled purging of `attempts` and `evidence_supported_findings`.
   - Withdrawal of consent in `consent_records` or a parent/student erasure request must immediately revoke teacher visibility and trigger hard deletion of the student's `attempts`, `redacted_explanation`, `evidence_supported_findings`, and exercise records within the legally required SLA.
5. **Security Controls**
   - Enforce TLS in transit, encryption at rest for PostgreSQL volumes and backups, short-lived OIDC tokens, strict CORS / same-origin protections, parameterized queries (zero string-interpolated SQL), and a shared distributed rate limiter (e.g., Redis or gateway-level) when running multiple backend instances.
   - Preserve zero third-party analytics, ad trackers, or client-side persistence of unsubmitted PII.

---

## 7. Phased Future Roadmap (Post-M10)

| Phase | Scope | Exit / Gate Criteria |
|---|---|---|
| **Phase A — Governance & Legal Readiness** | Teacher content review (`M01`–`M06`, `D01`–`D06`, `E01`–`E06`), dual-reviewer prerequisite graph approvals, safeguarding review of `terms.json` + verified regional helpline, DPDP Act 2023 legal counsel sign-off. | Signed review logs in `docs/REVIEWS/`, verified `docs/PRIVACY.md` terms, and legal approval of consent flows. |
| **Phase B — Identity, Consent & Persistence Foundation** | PostgreSQL setup + migrations, OIDC authentication integration, `consent_records` enforcement, RBAC & resource-level authorization tests covering the full access-control matrix. | Automated authorization tests prove zero cross-class/cross-school leakage and hard block without active consent. |
| **Phase C — Student Portal** | Authenticated student practice flows, persistent `attempts`, `evidence_supported_findings`, exercise history, personal progress views, and data-export/deletion self-service. | E2E tests verify tentative pattern checks are never stored/shown as confirmed findings; WCAG 2.2 AA compliance verified. |
| **Phase D — Teacher Portal** | Class-level misconception trend summaries (with minimum cohort privacy thresholds), assignment management, and consent-gated individual student insight views. | Teacher authorization tests pass; zero unapproved graph paths displayed as reviewed. |
| **Phase E — Empirical Evaluation** | Independent, human-labelled dataset evaluation of diagnostic precision/recall and pilot usability feedback. | Published evaluation methodology before any diagnostic accuracy figure is reported. |
