# TESTING.md — CampusPrep (IT643)

**Repository:** `https://github.com/diajain315/CampusPrep`
**Execution Date:** `2026-12-09`

Primary business rules tested: 5/5.

## 1. Five Primary Business Rules — Traceability Matrix

| Rule | Test file:line | If untested — what stops you |
| --- | --- | --- |
| **1. Institutional Verification Barrier** | `backend/tests/test_google_auth.py:44` (`test_reject_claims`), `:49` (`test_signature`), `:54` (`test_session_lifecycle_and_roles`), `:77` (`test_denied_accounts`); `backend/tests/test_user_profile.py:68` (`test_subsequent_google_login_never_overwrites_corrected_name`) | Tested (Unit + Integration; Google token verification stubbed) |
| **2. Recruitment Contribution Eligibility** | `backend/tests/test_eligibility_and_admin_auth.py:35` (`test_recruitment_contribution_eligibility_rules`); `backend/tests/test_recruitment_workflow_e2e.py:11` (`test_complete_recruitment_workflow_end_to_end`) | Tested (Unit + Backend API E2E) |
| **3. Selection Round Sequence Continuity** | `backend/tests/test_business_rule_2_selection_rounds.py:33` (`test_adding_rounds_sequentially_succeeds`), `:55` (`test_adding_round_with_sequence_gap_raises_exception`), `:76` (`test_adding_duplicate_round_number_raises_exception`), `:96` (`test_empty_selection_process_fails_validation`) | Tested (Integration + Backend API E2E) |
| **4. Moderation Visibility Guard** | `backend/tests/test_business_rule_3_moderation_visibility.py:54` (`test_new_submission_starts_in_pending_status_and_is_hidden`), `:62` (`test_moderator_approval_publishes_submission`), `:81` (`test_urgent_report_quarantines_content_to_under_review`), `:105` (`test_non_urgent_report_marks_as_reported_retaining_public_visibility`); `backend/tests/test_architectural_decision_3_content_revisions.py:48,73`; `backend/tests/test_invariant_anti_self_approval.py:56,75,96,115` | Tested (Integration) |
| **5. Identity Whitelist Isolation** | `backend/tests/test_business_rule_4_identity_whitelist.py:14` (`test_public_author_serializer_whitelists_only_pseudonym_and_affiliation`), `:43` (`test_alumni_qualification_affiliation_label`); `backend/tests/test_user_profile.py:117` (`test_profile_endpoint_privacy_and_one_time_patch`), `:158` (`test_reveal_identity_requires_confirmed_name`) | Tested (Integration) |

### Supplementary Test Coverage
- **Personal Workspace Isolation:** `backend/tests/test_business_rule_5_workspace_isolation.py`
- **Admin Auth, Company & Drive Management, Audit Logging:** `backend/tests/test_admin_company_management.py`, `backend/tests/test_admin_user_management.py`, `backend/tests/test_eligibility_and_admin_auth.py`
- **Brevo HTTPS Email, Personalization, Staging & Reminders:** `backend/tests/test_brevo_https_email.py`, `backend/tests/test_workspace_todo_and_reminders.py`
- **Glossary Lint Guard:** `backend/tests/test_glossary_lint.py`

---

## 2. One Weak Test and Why

- **Weak Test:** `frontend/src/test/ModerationDashboard.test.tsx:24-36` (`renders moderation queue with risk-aware severity indicators when role is Moderator`)
- **Why It Is Weak:** The test only asserts that `"Content Moderation Center"`, `"URGENT RISK"`, and `"LEGAL OR NDA VIOLATION"` render on initial mount. It does **not** simulate clicking `Approve`, `Reject`, `Suppress`, or `Dismiss`, nor does it assert that `apiClient.resolveContentReport` or `apiClient.resolveContentRevision` is called with the expected arguments or that the UI updates afterward.
- **How to Improve:** Add `userEvent.click` on the action button and assert `expect(resolveSpy).toHaveBeenCalledWith('rep-1', 'SUPPRESS')` plus removal/status update in the DOM.

---

## 3. Latest Execution Results (Fresh Run: `2026-12-09`)

### Backend (Verified Passing — Isolated Python 3.13.14 Virtual Environment)
- **Pytest (`cd backend; .\.venv\Scripts\python.exe -m pytest -v`):** **80 / 80 passed** in `50.10s` (single full execution, including `tests/test_glossary_lint.py` against root `UBIQUITOUS_LANGUAGE.md`).
- **Environment:** `Python 3.13.14`, `Django 6.1.4`, `pytest 9.2.0`, `pytest-django 4.14.0`, `google-auth 2.40.3`, isolated SQLite `:memory:` test database (`USE_POSTGRES_FOR_TESTS` unset).
- **Django System Check (`cd backend; .\.venv\Scripts\python.exe manage.py check`):** **0 issues** (`System check identified no issues (0 silenced).`).

### Frontend (Verified Passing)
- **Vitest (`cd frontend; npm run test`):** **8 test files, 18 / 18 passed** in `25.70s` (`AdminCompanyAndDrive.test.tsx`, `AuthContext.test.tsx`, `CompanyCard.test.tsx`, `GoogleLogin.test.tsx`, `ModerationDashboard.test.tsx`, `SearchAndFilters.test.tsx`, `SelectionRoundTimeline.test.tsx`, `WorkspaceView.test.tsx`).
- **TypeScript (`cd frontend; npm run typecheck`):** **0 errors** (`tsc --noEmit`).
- **Production Build (`cd frontend; npm run build`):** **Passed** (`vite build` in `5.06s`).

---

## 4. Testing Limitations

1. **SQLite vs. PostgreSQL:** Backend tests run against isolated SQLite `:memory:`, not live Neon PostgreSQL.
2. **No Browser E2E:** Backend API E2E tests use Django's `Client`; no Playwright/Cypress browser E2E suite is executed.
3. **Code Coverage:** Coverage percentage is not measured in this run.
4. **Mocked External Dependencies:** Google `verify_oauth2_token` and Brevo HTTPS `urlopen` calls are stubbed/mocked in tests.
