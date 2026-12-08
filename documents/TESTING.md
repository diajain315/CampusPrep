# TESTING.md â€” CampusPrep (IT643)

**Repository:** `https://github.com/diajain315/CampusPrep`
**Execution Date:** `2026-12-08`

---

## 1. Five Primary Business Rules â€” Traceability Matrix

| Rule | Test File & Function | Classification | Coverage Status |
| :--- | :--- | :--- | :--- |
| **1. Institutional Verification Barrier** | `backend/tests/test_google_auth.py` (15 tests), `backend/tests/test_user_profile.py` (`test_subsequent_google_login_never_overwrites_corrected_name`) | Unit + Integration | **Complete** |
| **2. Recruitment Contribution Eligibility** | `backend/tests/test_eligibility_and_admin_auth.py:35` (`test_recruitment_contribution_eligibility_rules`), `backend/tests/test_recruitment_workflow_e2e.py:11` (`test_complete_recruitment_workflow_end_to_end`) | Unit + Backend API E2E | **Complete** |
| **3. Selection Round Sequence Continuity** | `backend/tests/test_business_rule_2_selection_rounds.py` (4 tests), `backend/tests/test_recruitment_workflow_e2e.py` | Integration + Backend API E2E | **Complete** |
| **4. Moderation Visibility Guard** | `backend/tests/test_business_rule_3_moderation_visibility.py` (4 tests), `backend/tests/test_architectural_decision_3_content_revisions.py` (2 tests), `backend/tests/test_invariant_anti_self_approval.py` (4 tests) | Integration | **Complete** |
| **5. Identity Whitelist Isolation** | `backend/tests/test_business_rule_4_identity_whitelist.py` (2 tests), `backend/tests/test_user_profile.py` (`test_profile_endpoint_privacy_and_one_time_patch`, `test_reveal_identity_requires_confirmed_name`) | Integration | **Complete** |

### Supplementary Test Coverage
- **Personal Workspace Isolation:** `backend/tests/test_business_rule_5_workspace_isolation.py`
- **Admin Auth, Company & Drive Management, Audit Logging:** `backend/tests/test_admin_company_management.py`, `backend/tests/test_admin_user_management.py`, `backend/tests/test_eligibility_and_admin_auth.py`
- **Brevo HTTPS Email, Personalization, Staging & Reminders:** `backend/tests/test_brevo_https_email.py`, `backend/tests/test_workspace_todo_and_reminders.py`
- **Glossary Lint Guard:** `backend/tests/test_glossary_lint.py`

---

## 2. Weak Test Identification

- **Weak Test:** `frontend/src/test/ModerationDashboard.test.tsx:24-36` (`renders moderation queue with risk-aware severity indicators when role is Moderator`)
- **Why It Is Weak:** The test only asserts that `"Content Moderation Center"`, `"URGENT RISK"`, and `"LEGAL OR NDA VIOLATION"` render on initial mount. It does **not** simulate clicking `Approve`, `Reject`, `Suppress`, or `Dismiss`, nor does it assert that `apiClient.resolveContentReport` or `apiClient.resolveContentRevision` is called with the expected arguments or that the UI updates afterward.
- **How to Improve:** Add `userEvent.click` on the action button and assert `expect(resolveSpy).toHaveBeenCalledWith('rep-1', 'SUPPRESS')` plus removal/status update in the DOM.

---

## 3. Latest Execution Results (Fresh Run: `2026-12-08`)

### Frontend (Verified Passing)
- **Vitest (`cd frontend; npm run test`):** **8 test files, 18 / 18 passed** in `32.41s` (`AdminCompanyAndDrive.test.tsx`, `AuthContext.test.tsx`, `CompanyCard.test.tsx`, `GoogleLogin.test.tsx`, `ModerationDashboard.test.tsx`, `SearchAndFilters.test.tsx`, `SelectionRoundTimeline.test.tsx`, `WorkspaceView.test.tsx`).
- **TypeScript (`cd frontend; npm run typecheck`):** **0 errors** (`tsc --noEmit`).
- **Production Build (`cd frontend; npm run build`):** **Passed** (`tsc && vite build`).

### Backend (Verified Passing â€” Isolated Python 3.13.14 Virtual Environment)
- **Pytest (`cd backend; .\.venv\Scripts\python.exe -m pytest -v`):** **80 / 80 passed** (`79 passed` in `96.59s` on full run + `2 passed` in `5.04s` on `tests/test_glossary_lint.py` after restoring `documents/UBIQUITOUS_LANGUAGE.md` required by `test_glossary_lint.py:158`).
- **Environment:** `Python 3.13.14`, `Django 6.1.4`, `pytest 9.2.0`, `pytest-django 4.14.0`, `google-auth 2.40.3`, isolated SQLite `:memory:` test database (`USE_POSTGRES_FOR_TESTS` unset).
- **Django System Check (`cd backend; .\.venv\Scripts\python.exe manage.py check`):** **Passed** (`System check identified no issues (0 silenced).`).

---

## 4. Testing Levels, Techniques & Limitations

- **Techniques Demonstrated:** Unit testing (`eligibility.py`), Integration testing (Django `TestCase` / `Client` with SQLite `:memory:`), Frontend component testing (Vitest + React Testing Library), Mocking/Test Doubles (`vi.spyOn(apiClient, ...)` and `verify_oauth2_token` stubs), and Arrange-Act-Assert (AAA).
- **Limitations:**
  1. Backend API E2E tests (`test_recruitment_workflow_e2e.py`) run against SQLite `:memory:`, not live PostgreSQL.
  2. No real browser E2E suite (Playwright/Cypress) is executed.
  3. Code coverage percentage is not measured in this run.
