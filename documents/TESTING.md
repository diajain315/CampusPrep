# TESTING.md — CampusPrep (IT643)

## 1. Five Primary Business Rules — Traceability Matrix

| Rule | Test file:line | If untested — what stops you |
| :--- | :--- | :--- |
| **1. Institutional Verification Barrier** | `backend/tests/test_google_auth.py` (15 tests), `backend/tests/test_user_profile.py:68` (`test_subsequent_google_login_never_overwrites_corrected_name`) | Tested (Unit + Integration) |
| **2. Recruitment Contribution Eligibility** | `backend/tests/test_eligibility_and_admin_auth.py:35` (`test_recruitment_contribution_eligibility_rules`), `backend/tests/test_recruitment_workflow_e2e.py:11` (`test_complete_recruitment_workflow_end_to_end`) | Tested (Unit + Backend API Integration) |
| **3. Selection Round Sequence Continuity** | `backend/tests/test_business_rule_2_selection_rounds.py` (4 tests), `backend/tests/test_recruitment_workflow_e2e.py:63` | Tested (Integration + Backend API E2E) |
| **4. Moderation Visibility Guard** | `backend/tests/test_business_rule_3_moderation_visibility.py` (4 tests), `backend/tests/test_architectural_decision_3_content_revisions.py` (2 tests), `backend/tests/test_invariant_anti_self_approval.py` (4 tests) | Tested (Integration) |
| **5. Identity Whitelist Isolation** | `backend/tests/test_business_rule_4_identity_whitelist.py` (2 tests), `backend/tests/test_user_profile.py:117` (`test_profile_endpoint_privacy_and_one_time_patch`), `backend/tests/test_user_profile.py:158` (`test_reveal_identity_requires_confirmed_name`) | Tested (Integration) |

- **Rules genuinely tested:** **5 / 5** (plus Personal Workspace User Isolation in `backend/tests/test_business_rule_5_workspace_isolation.py`, and regression tests in `backend/tests/test_admin_company_management.py` and `backend/tests/test_admin_user_management.py`).
- **Integration vs. Browser E2E:** Backend API E2E tests (`test_recruitment_workflow_e2e.py`) run against an isolated SQLite database via Django's `Client`. Real browser E2E tests (Playwright) are **not yet executed**.

## 2. Weak Test Identification

- **Weak Test:** `frontend/src/test/ModerationDashboard.test.tsx:22-33`
- **Why It Is Weak:** The test only checks that the heading and `"URGENT RISK"` badge text render on initial mount. It does not assert that clicking `Approve` or `Reject` invokes `resolveContentReport` with the expected arguments or updates the UI state after resolution.

## 3. Latest Execution Results

- **Backend (`pytest -v`):** **57 / 57 passed** in `12.03s` (isolated SQLite test database).
- **Frontend (`vitest run`):** **7 test files, 13 / 13 passed**.
- **Frontend Typecheck (`tsc --noEmit`):** **0 errors**.
- **Frontend Build (`vite build`):** **Built in `2.27s`**.
