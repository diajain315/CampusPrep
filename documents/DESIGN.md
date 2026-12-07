# DESIGN.md — CampusPrep (IT643)

## A. Five Primary Business Rules (Plain English)

1. **Institutional Verification Barrier:** Only users who have authenticated with a verified `@dau.ac.in` Google Workspace account may author Campus Drive intelligence, Interview Experiences, or Preparation Resources.
2. **Recruitment Contribution Eligibility:** A student may submit an Interview Experience for a Job Role only when their institutional account is verified, academic onboarding is complete, their Academic Programme is eligible for that Job Role, their Expected Graduation Year satisfies the role's full-time or internship/PPO criteria, and they confirm actual participation.
3. **Selection Round Sequence Continuity:** Selection Rounds within a role-specific Selection Process must form a strictly contiguous `1..N` sequence without gaps or duplicate round numbers.
4. **Moderation Visibility Guard:** Public feeds expose only content whose Publication Status is in `PUBLIC_VISIBLE_STATUSES` (`APPROVED` or `REPORTED`). `PENDING`, `CHANGES_REQUESTED`, `REJECTED`, and `REMOVED` records are excluded; when a `ContentRevision` is submitted for an already-published record, the live record remains visible in `APPROVED` while the revision awaits moderation, and moderators cannot approve or resolve their own records (Anti-Self-Approval).
5. **Identity Whitelist Isolation:** Public API responses never serialize private account fields (`email`, `google_sub`, `password`, or `student_id` unless explicitly opted-in per contribution after name confirmation). Public attribution defaults to the opaque `User.username` (`Anonymous Username`) + `affiliationLabel`.

---

## B. Three Genuine Design Decisions

### Decision 1: Role-Specific `SelectionProcess` & `JobRole` Eligibility
- **Principle Applied:** Cohesion & Domain Modeling (aligning database schema with real-world entity ownership).
- **Location:** `backend/apps/drives/models.py:120-185`
- **Before:** Selection rounds and eligibility were tied directly to `CampusDrive`, forcing all roles in a drive to share one selection pipeline and one programme list.
- **Why It Changed:** Companies recruit different programmes (e.g., B.Tech ICT vs. M.Sc. DS) for different roles in the same drive, with distinct rounds and compensation (annual CTC vs. monthly stipend).
- **Result & Trade-off:** `SelectionProcess` is `OneToOneField(JobRole)`, and `eligible_programmes` / `eligible_graduation_years` live on `JobRole`. This adds one join when rendering a drive, but eliminates impossible mixed-role workarounds.

### Decision 2: Centralized `check_recruitment_contribution_eligibility` Domain Service
- **Principle Applied:** Don't Repeat Yourself (DRY) & Separation of Transport from Domain Policy.
- **Location:** `backend/apps/experiences/eligibility.py:1-42`, invoked by `backend/apps/common/api_views.py:276`
- **Before:** Eligibility checks were fragmented or UI-only, risking direct API bypasses.
- **Why It Changed:** Full-time roles match `expected_graduation_year == recruitment_year`, whereas internships/PPOs use explicit `eligible_graduation_years` and programme lists.
- **Result & Trade-off:** One authoritative domain function enforces all 5 eligibility gates server-side, returning `(eligible, reason)` for clear HTTP `403` responses.

### Decision 3: Atomic One-Time Name Correction & Admin Audit Logging
- **Principle Applied:** Information Hiding & Concurrency Safety.
- **Location:** `backend/apps/users/services.py:34-55` (`update_user_name_once`), `backend/apps/users/models.py:17` (`name_updated_at`)
- **Before:** Profile updates lacked server-side concurrency guards, allowing parallel requests to overwrite names repeatedly.
- **Why It Changed:** Subsequent Google sign-ins and concurrent `PATCH` requests must never overwrite a confirmed name.
- **Result & Trade-off:** `User.objects.filter(pk=user.pk, name_updated_at__isnull=True).update(...)` inside `transaction.atomic()` guarantees at-most-once self-service correction without pessimistic row locks.

---

## C. Architecture Boundary

- **Boundary:** **Google Identity Verification Boundary** (`backend/apps/users/google_auth.py:17-58` ↔ `google.oauth2.id_token.verify_oauth2_token`).
- **Dependency Direction:** `google_auth.authenticate_google` calls `verify_oauth2_token` (external Google SDK) and translates verified claims into internal `User` domain state (`@dau.ac.in` enforcement, `student_id` extraction, `name_updated_at` preservation). Core domain models and services (`User`, `eligibility.py`, `api_views.py`) never import or depend on the Google SDK.
- **Testability:** Backend tests (`backend/tests/test_google_auth.py`, `backend/tests/test_user_profile.py:68`) substitute `apps.users.google_auth.verify_oauth2_token` with a test double to verify all domain rules without live Google network calls.

---

## D. AI Usage Disclosure

- **Tools Used:** ChatGPT, OpenAI Codex, and Antigravity (Gemini) for schema refactoring, REST API wiring, frontend redesign, and test generation.
- **Rejected AI Suggestion (Pending Team Confirmation):** Rejected keeping `DevelopmentDataAdapter` as a silent fallback in `frontend/src/lib/api/client.ts` when backend APIs fail, because silent fixture fallbacks mask real integration errors and violate production data integrity.
