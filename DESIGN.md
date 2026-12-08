# DESIGN.md â€” CampusPrep (IT643)

**Repository:** `https://github.com/diajain315/CampusPrep`
**Frontend (Vercel):** `https://campus-prep-two.vercel.app`
**Backend (Render):** `https://campusprep-9jai.onrender.com`
**Database:** Neon Serverless PostgreSQL

---

## A. Five Primary Business Rules (Plain English)

1. **Institutional Verification Barrier:** Only users who have authenticated with a verified `@dau.ac.in` Google Workspace account may author Campus Drive intelligence, Interview Experiences, or Preparation Resources.
   - **Enforcement:** `backend/apps/users/google_auth.py:17-67` (`authenticate_google`) enforces `hd == settings.INSTITUTION_DOMAIN` (`dau.ac.in`), `email_verified is True`, and sets `is_verified_contributor = True`.
   - **Valid / Invalid:** `@dau.ac.in` Google ID token â†’ `200 OK` session; non-DAU domain or unverified email â†’ `PermissionDenied` (`403`).
   - **Tests:** `backend/tests/test_google_auth.py`, `backend/tests/test_business_rule_1_verification_barrier.py`.

2. **Recruitment Contribution Eligibility:** A student may submit an Interview Experience for a Job Role only when their institutional account is verified, academic onboarding is complete, their Academic Programme is eligible for that Job Role, their Expected Graduation Year satisfies the role's full-time or internship/PPO criteria, and they confirm actual participation.
   - **Enforcement:** `backend/apps/experiences/eligibility.py:1-49` (`check_recruitment_contribution_eligibility`), invoked by `backend/apps/common/api_views.py`. Fail-closed: unconfigured programme lists or missing internship/PPO graduation years are rejected.
   - **Valid / Invalid:** Verified, onboarded B.Tech ICT student matching `recruitment_year` with `participation_confirmed=True` â†’ `(True, "Eligible")`; missing onboarding or mismatched graduation year â†’ `(False, reason)` (`403`).
   - **Tests:** `backend/tests/test_eligibility_and_admin_auth.py:35` (`test_recruitment_contribution_eligibility_rules`), `backend/tests/test_recruitment_workflow_e2e.py:11`.

3. **Selection Round Sequence Continuity:** Selection Rounds within a role-specific Selection Process must form a strictly contiguous `1..N` sequence without gaps or duplicate round numbers.
   - **Enforcement:** `backend/apps/drives/services.py` (`DriveService`) validates contiguous `round_number` sequencing (`1..N`) and raises `SequenceGapException` / `DuplicateRoundNumberException`.
   - **Tests:** `backend/tests/test_business_rule_2_selection_rounds.py`, `backend/tests/test_recruitment_workflow_e2e.py`.

4. **Moderation Visibility Guard:** Public feeds expose only content whose Publication Status is in `PUBLIC_VISIBLE_STATUSES` (`APPROVED` or `REPORTED`). `DRAFT`, `PENDING`, `CHANGES_REQUESTED`, `UNDER_REVIEW`, `REJECTED`, and `REMOVED` records are excluded; when a `ContentRevision` is submitted for an already-published record, the live record remains visible in `APPROVED` while the revision awaits moderation, and moderators cannot approve or resolve their own records (**Anti-Self-Approval**).
   - **Enforcement:** `backend/apps/common/enums.py` (`PUBLIC_VISIBLE_STATUSES`), `backend/apps/moderation/services.py` (`ModerationService.review_submission`, `ModerationService.resolve_record_owner_id`).
   - **Tests:** `backend/tests/test_business_rule_3_moderation_visibility.py`, `backend/tests/test_architectural_decision_3_content_revisions.py`, `backend/tests/test_invariant_anti_self_approval.py`.

5. **Identity Whitelist Isolation:** Public API responses never serialize private account fields (`email`, `google_sub`, `password`, or `student_id` unless explicitly opted-in per contribution via `reveal_identity=True` after name confirmation). Public attribution defaults to the opaque `User.username` (`Anonymous Username`) + `affiliationLabel`.
   - **Enforcement:** `backend/apps/users/serializers.py` (explicit `fields = [...]` whitelist), `backend/apps/users/services.py:13-21` (`set_identity_visibility`).
   - **Tests:** `backend/tests/test_business_rule_4_identity_whitelist.py`, `backend/tests/test_user_profile.py`.

*Additional Verified Invariants:* Personal Workspace row-level isolation (`backend/apps/workspace/services.py`, `test_business_rule_5_workspace_isolation.py`), Cross-Drive Round Invariant (`test_invariant_round_detail_same_drive.py`), and Atomic One-Time Name Correction (`backend/apps/users/services.py:34-53`).

---

## B. Three Genuine Design Decisions

### Decision 1: Role-Specific `SelectionProcess` & `JobRole` Eligibility
- **Principle Applied:** High Cohesion & Domain Modeling.
- **Location:** `backend/apps/drives/models.py` (`JobRole`, `SelectionProcess`, `SelectionRound`).
- **Original Problem:** Selection rounds and eligibility were tied directly to `CampusDrive`, forcing all roles in a drive to share one selection pipeline and one programme list.
- **Current Implementation:** `SelectionProcess` is `OneToOneField(JobRole)`, and `eligible_programmes` / `eligible_graduation_years` live on `JobRole` alongside role-specific compensation (`total_ctc`, `base_salary`, `monthly_stipend`).
- **Trade-off:** Adds one join when rendering a drive, but eliminates impossible mixed-role workarounds.
- **Tests:** `backend/tests/test_design_refactoring_regressions.py`, `backend/tests/test_recruitment_workflow_e2e.py`.

### Decision 2: Centralized `check_recruitment_contribution_eligibility` Domain Service
- **Principle Applied:** DRY & Separation of Transport from Domain Policy.
- **Location:** `backend/apps/experiences/eligibility.py:1-49`, invoked by `backend/apps/common/api_views.py`.
- **Original Problem:** Eligibility checks were fragmented or UI-only, risking direct API bypasses.
- **Current Implementation:** One authoritative pure-Python domain function enforces all 5 eligibility gates server-side, returning `(eligible, reason)` for clear HTTP `403` responses.
- **Trade-off:** Requires passing `JobRole` and `User` instances, but guarantees identical enforcement across all endpoints and tests.
- **Tests:** `backend/tests/test_eligibility_and_admin_auth.py:35`.

### Decision 3: Atomic One-Time Name Correction & Admin Audit Logging
- **Principle Applied:** Information Hiding & Concurrency Safety.
- **Location:** `backend/apps/users/services.py:34-78` (`update_user_name_once`, `admin_correct_user_name`), `backend/apps/users/models.py` (`name_updated_at`, `AdminAuditLog`).
- **Original Problem:** Profile updates lacked server-side concurrency guards, allowing parallel requests to overwrite names repeatedly.
- **Current Implementation:** `User.objects.filter(pk=user.pk, name_updated_at__isnull=True).update(...)` inside `transaction.atomic()` guarantees at-most-once self-service correction without pessimistic row locks. Subsequent corrections require `admin_correct_user_name` (`backend/apps/users/services.py:56-78`), which writes to Python `audit_logger` (`apps.users.audit`), while persistent `AdminAuditLog` database records are created in the API caller (`backend/apps/users/api_views.py:269, 299, 319`).
- **Tests:** `backend/tests/test_user_profile.py`, `backend/tests/test_admin_user_management.py`.

---

## C. Supplementary Design Decision: Brevo HTTPS Email Backend Migration

- **Original Problem:** Render's free/standard web service environment restricts outbound SMTP ports (`25`, `465`, `587`), causing SMTP email delivery to time out or fail.
- **Current Implementation:** `backend/apps/common/email_backend.py:50-185` (`BrevoHTTPSEmailBackend`) subclasses Django's `BaseEmailBackend` and dispatches transactional emails over HTTPS (`https://api.brevo.com/v3/smtp/email`, port `443`) using `urllib.request` with retryable status handling (`429, 500, 502, 503, 504`).
- **Why No Microservice:** Using Django's `BaseEmailBackend` abstraction keeps reminder business logic (`backend/apps/workspace/reminders.py`) completely decoupled from transport without introducing a separate service or message broker.
- **Staging & Scheduler Limitations:** `_apply_staging_policy` (`email_backend.py:35-47`) restricts/redirects recipients when `EMAIL_STAGING_MODE=True`. Scheduled reminders (`send_task_reminders.py`) require an external cron/scheduler trigger; automatic background scheduling is not built into the web process.
- **Tests:** `backend/tests/test_brevo_https_email.py`, `backend/tests/test_workspace_todo_and_reminders.py`.

---

## D. Software Design Principles & Patterns (Verified in Code)

- **Single Responsibility Principle (SRP):** `eligibility.py` handles only eligibility evaluation; `email_backend.py` handles only Brevo HTTP transport; `google_auth.py` handles only Google ID token verification and user provisioning.
- **Open/Closed Principle (OCP) & Adapter Pattern:** `BrevoHTTPSEmailBackend(BaseEmailBackend)` adapts Django's `send_mail` interface to Brevo's REST API without modifying callers.
- **Service Layer Pattern:** Domain invariants live in `apps/*/services.py` (`DriveService`, `ModerationService`, `WorkspaceService`, `users/services.py`), decoupled from DRF views.
- **Fail-Safe Defaults:** `check_recruitment_contribution_eligibility` fails closed when `eligible_programmes` or `eligible_graduation_years` are empty (`eligibility.py:18-19, 35-39`).

---

## E. System Architecture & Boundaries

- **Architecture:** Modular monolithic Django + DRF backend on **Render** (`https://campusprep-9jai.onrender.com`), React + TypeScript + Vite SPA on **Vercel** (`https://campus-prep-two.vercel.app`) with same-origin `/api/*` proxy (`frontend/vercel.json`), and **Neon Serverless PostgreSQL** (`dj-database-url` + `psycopg`).
- **Authentication & CSRF:** Google Identity Services (`@react-oauth/google` / GSI) â†’ `POST /api/v1/auth/google/` â†’ Django session cookie + CSRF token.

```mermaid
flowchart LR
    User["DAU Student / Alumni / Staff"] -->|HTTPS| Vercel["Vercel SPA (frontend/vercel.json)"]
    Vercel -->|/api/* proxy| Render["Render Django + DRF"]
    Render -->|Google ID Token| GIS["Google Identity Services"]
    Render -->|SQL / SSL| Neon["Neon Serverless PostgreSQL"]
    Render -->|HTTPS :443| Brevo["Brevo Transactional API"]
```

- **Protected Boundaries:**
  1. **Google Identity Verification Boundary:** `backend/apps/users/google_auth.py:17-20` isolates `google.oauth2.id_token.verify_oauth2_token` from domain models/views.
  2. **Email Provider Boundary:** `backend/apps/common/email_backend.py` isolates Brevo HTTP calls behind Django's `BaseEmailBackend`.
  3. **Frontend API Client Boundary:** `frontend/src/lib/api/client.ts` isolates HTTP/adapter calls from React components.

---

## F. AI Usage Disclosure

- **Tools & Actual Purposes:**
  - **ChatGPT:** Requirements clarification, domain modeling, and architectural trade-off discussions *(Team Confirmation Required for early-phase prompts)*.
  - **OpenAI Codex:** Backend schema refactoring, DRF API view wiring, and automated test generation.
  - **Antigravity (Gemini):** Frontend integration, error-surfacing fixes (`ContributeExperienceForm.tsx`), deployment configuration (`frontend/vercel.json`), and IT643 documentation alignment.
- **Human Verification:** All AI-generated changes were verified through code inspection, `pytest` (80/80) and `vitest` (18/18) execution, `tsc --noEmit`, `manage.py check`, and live Vercel/Render deployment testing.
- **Rejected AI Suggestion:**
  - **Proposal:** Keep `DevelopmentDataAdapter` (`frontend/src/lib/api/adapter.ts`) as a silent fallback in `frontend/src/lib/api/client.ts` whenever live backend API calls fail.
  - **Why Rejected:** Silent fixture fallbacks mask real HTTP/database/CORS failures (such as `500` or `403` responses) and present fabricated demo data as live institutional records.
  - **Selected Implementation:** Fail loudly on live API errors and surface backend error messages directly in the UI (`ContributeExperienceForm.tsx:133-138`).
