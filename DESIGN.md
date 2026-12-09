# DESIGN.md - CampusPrep (IT643)

**Repository:** `https://github.com/diajain315/CampusPrep`
**Frontend (Vercel):** `https://campus-prep-two.vercel.app`
**Backend (Render):** `https://campusprep-9jai.onrender.com`
**Database:** Neon Serverless PostgreSQL

---

## A. Five Primary Business Rules (Plain English)

1. **Institutional Verification Barrier:** Only users who have authenticated with a verified `@dau.ac.in` Google Workspace account may author Campus Drive intelligence, Interview Experiences, or Preparation Resources.
   - **Enforcement:** `backend/apps/users/google_auth.py:24-72` (`authenticate_google`) enforces `hd == settings.INSTITUTION_DOMAIN` (`dau.ac.in`), `email_verified is True`, and sets `is_verified_contributor = True`.
   - **Valid / Invalid:** `@dau.ac.in` Google ID token -> `200 OK` session; non-DAU domain or unverified email -> `PermissionDenied` (`403`).
   - **Tests:** `backend/tests/test_google_auth.py:44,49,54,77`, `backend/tests/test_business_rule_1_verification_barrier.py`.

2. **Recruitment Contribution Eligibility:** A student may submit an Interview Experience for a Job Role only when their institutional account is verified, academic onboarding is complete, their Academic Programme is eligible for that Job Role, their Expected Graduation Year satisfies the role's full-time or internship/PPO criteria, and they confirm actual participation.
   - **Enforcement:** `backend/apps/experiences/eligibility.py:1-49` (`check_recruitment_contribution_eligibility`), invoked by `backend/apps/common/api_views.py`. Fail-closed: unconfigured programme lists or missing internship/PPO graduation years are rejected.
   - **Valid / Invalid:** Verified, onboarded B.Tech ICT student matching `recruitment_year` with `participation_confirmed=True` -> `(True, "Eligible")`; missing onboarding or mismatched graduation year -> `(False, reason)` (`403`).
   - **Tests:** `backend/tests/test_eligibility_and_admin_auth.py:35`, `backend/tests/test_recruitment_workflow_e2e.py:11`.

3. **Selection Round Sequence Continuity:** Selection Rounds within a role-specific Selection Process (per `JobRole`) must form a strictly contiguous `1..N` sequence without gaps or duplicate round numbers.
   - **Enforcement:** `backend/apps/drives/services.py:10` (`DriveService`) validates contiguous `round_number` sequencing (`1..N`) and raises `SequenceGapException` / `DuplicateRoundNumberException`.
   - **Tests:** `backend/tests/test_business_rule_2_selection_rounds.py:33,55,76,96`, `backend/tests/test_recruitment_workflow_e2e.py`.

4. **Moderation Visibility Guard:** Public feeds expose only content whose Publication Status is in `PUBLIC_VISIBLE_STATUSES` (`APPROVED` or `REPORTED`). `DRAFT`, `PENDING`, `CHANGES_REQUESTED`, `UNDER_REVIEW`, `REJECTED`, and `REMOVED` records are excluded; when a `ContentRevision` is submitted for an already-published record, the live record remains visible in `APPROVED` while the revision awaits moderation, and moderators cannot approve or resolve their own records (**Anti-Self-Approval**).
   - **Enforcement:** `backend/apps/common/enums.py:36` (`PUBLIC_VISIBLE_STATUSES`), `backend/apps/moderation/services.py:15` (`ModerationService`).
   - **Tests:** `backend/tests/test_business_rule_3_moderation_visibility.py:54,62,81,105`, `backend/tests/test_architectural_decision_3_content_revisions.py:48,73`, `backend/tests/test_invariant_anti_self_approval.py:56,75,96,115`.

5. **Identity Whitelist Isolation:** Public API responses never serialize private account fields (`email`, `google_sub`, `password`, or `student_id` unless explicitly opted-in per contribution via `reveal_identity=True` after name confirmation). Public attribution defaults to the opaque `User.username` (`Anonymous Username`) + `affiliationLabel`.
   - **Enforcement:** `backend/apps/users/serializers.py:5` (`PublicAuthorSerializer` explicit `fields = [...]` whitelist), `backend/apps/users/services.py:13-21` (`set_identity_visibility`).
   - **Tests:** `backend/tests/test_business_rule_4_identity_whitelist.py:14,43`, `backend/tests/test_user_profile.py:117,158`.

---

## B. Three Genuine Design Decisions

### Decision 1: Role-Specific `SelectionProcess` & `JobRole` Eligibility
- **Principle Applied:** Single Responsibility Principle (SRP) & Domain Boundary Alignment.
- **Location:** `backend/apps/drives/models.py:120` (`JobRole`), `backend/apps/drives/models.py:177` (`SelectionProcess`), `backend/apps/drives/models.py:184` (`SelectionRound`).
- **Before:** Selection rounds and eligibility were tied directly to `CampusDrive`, forcing all roles in a drive to share one selection pipeline and one programme list.
- **Why Problematic:** Companies recruit different programmes (e.g., B.Tech ICT vs. M.Sc. DS) for different roles in the same drive, with distinct rounds and compensation (annual CTC vs. monthly stipend).
- **Current Implementation:** `SelectionProcess` is `OneToOneField(JobRole)`, and `eligible_programmes` / `eligible_graduation_years` live on `JobRole`.
- **Trade-off:** Adds one join when rendering a drive, but eliminates impossible mixed-role workarounds.
- **Tests:** `backend/tests/test_design_refactoring_regressions.py`, `backend/tests/test_recruitment_workflow_e2e.py`.

### Decision 2: Centralized `check_recruitment_contribution_eligibility` Domain Service
- **Principle Applied:** DRY & Separation of Transport from Domain Policy (SRP).
- **Location:** `backend/apps/experiences/eligibility.py:1-49`, invoked by `backend/apps/common/api_views.py`.
- **Before:** Eligibility checks were fragmented or UI-only, risking direct API bypasses.
- **Why Problematic:** Full-time roles match `expected_graduation_year == recruitment_year`, whereas internships/PPOs use explicit `eligible_graduation_years` and programme lists.
- **Current Implementation:** One authoritative pure-Python domain function enforces all 5 eligibility gates server-side, returning `(eligible, reason)` for clear HTTP `403` responses.
- **Trade-off:** Requires passing `JobRole` and `User` instances, but guarantees identical enforcement across all endpoints and tests.
- **Tests:** `backend/tests/test_eligibility_and_admin_auth.py:35`.

### Decision 3: Atomic One-Time Name Correction & Admin Audit Logging
- **Principle Applied:** Single Responsibility Principle (SRP) & Boundary Separation (domain mutation vs. API audit persistence).
- **Location:** `backend/apps/users/services.py:34-78` (`update_user_name_once`, `admin_correct_user_name`), `backend/apps/users/models.py:133` (`AdminAuditLog`), `backend/apps/users/api_views.py:269,299,319`.
- **Before:** Profile updates lacked server-side concurrency guards, allowing parallel requests to overwrite names repeatedly.
- **Why Problematic:** Subsequent Google sign-ins and concurrent `PATCH` requests could overwrite a confirmed name.
- **Current Implementation:** `User.objects.filter(pk=user.pk, name_updated_at__isnull=True).update(...)` inside `transaction.atomic()` guarantees at-most-once self-service correction without pessimistic row locks. Subsequent corrections require `admin_correct_user_name` (`services.py:56-78`), which writes to Python `audit_logger`, while persistent `AdminAuditLog` database records are created in the API caller (`api_views.py:269,299,319`).
- **Tests:** `backend/tests/test_user_profile.py:35,53,92`, `backend/tests/test_admin_user_management.py`.

---

## C. Protected Architecture Boundary

- **Primary Boundary:** **Email Provider Boundary** (`backend/apps/common/email_backend.py:50-185`, `BrevoHTTPSEmailBackend(BaseEmailBackend)`).
- **Where Core Logic Stops & External Dependency Begins:** Reminder business logic (`backend/apps/workspace/reminders.py`) builds `EmailMultiAlternatives` messages and calls Django's `send_mail` / `EmailMessage.send()`. `BrevoHTTPSEmailBackend` translates those messages into HTTPS `POST` requests to `https://api.brevo.com/v3/smtp/email` (port `443`), isolating the application from Brevo's REST API and Render's outbound SMTP port restrictions (`25`, `465`, `587`).
- **Open/Closed & Adapter Pattern:** Subclassing Django's `BaseEmailBackend` adapts Django's mail interface to Brevo HTTPS without modifying callers.
- **Scheduler Limitation:** `send_task_reminders.py` requires an external cron/scheduler trigger; automatic background scheduling is not built into the web process.
- **Supplementary Boundary:** **Google Identity Verification Boundary** (`backend/apps/users/google_auth.py:17-21`, `verify_google_credential(credential)`) isolates `google.oauth2.id_token.verify_oauth2_token` from ORM/provisioning (`authenticate_google`, lines `24-72`).

---

## D. AI Usage Disclosure

- **Tools & Actual Purposes:**
  - **ChatGPT:** Requirements clarification, domain modeling, and architectural trade-off discussions *(Team Confirmation Required for early-phase prompts)*.
  - **OpenAI Codex:** Backend schema refactoring, DRF API view wiring, and automated test generation.
  - **Antigravity (Gemini):** Frontend integration, error-surfacing fixes (`ContributeExperienceForm.tsx`), deployment configuration (`frontend/vercel.json`), and IT643 documentation alignment.
- **Human Verification:** Verified through code inspection, `pytest` (`80/80`), `vitest` (`18/18`), `tsc --noEmit`, `manage.py check`, and live Vercel/Render testing.
- **Rejected AI Suggestion:**
  - **Proposal:** Keep `DevelopmentDataAdapter` (`frontend/src/lib/api/adapter.ts`) as a silent fallback in `frontend/src/lib/api/client.ts` whenever live backend API calls fail.
  - **Why Rejected:** Silent fixture fallbacks mask real HTTP/database/CORS failures and present fabricated demo data as live institutional records.
  - **Selected Implementation & Honest Note:** `ContributeExperienceForm.tsx:133-138` surfaces backend error messages directly in the UI. Note: `frontend/src/lib/api/client.ts:54-60` (`getCompanyBySlug`) and `:223-230` (`isBookmarked`) still catch errors and return `null`/`false` rather than throwing.
