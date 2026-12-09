# TESTING.md - CampusPrep (IT643)

**Repository:** `https://github.com/diajain315/CampusPrep`
**Execution Date:** `2026-12-09`

Primary business rules tested: 5/5.

## 1. Five Primary Business Rules - Traceability Matrix

| Rule | Test file:line | If untested - what stops you |
| --- | --- | --- |
| **1. Institutional Verification Barrier** | `backend/tests/test_google_auth.py:44` (`test_reject_claims`), `:49` (`test_signature`), `:54` (`test_session_lifecycle_and_roles`), `:77` (`test_denied_accounts`); `backend/tests/test_user_profile.py:68` (`test_subsequent_google_login_never_overwrites_corrected_name`) | Tested (Unit + Integration; Google token verification stubbed) |
| **2. Recruitment Contribution Eligibility** | `backend/tests/test_eligibility_and_admin_auth.py:35` (`test_recruitment_contribution_eligibility_rules`); `backend/tests/test_recruitment_workflow_e2e.py:11` (`test_complete_recruitment_workflow_end_to_end`) | Tested (Unit + Backend API E2E) |
| **3. Selection Round Sequence Continuity** | `backend/tests/test_business_rule_2_selection_rounds.py:33` (`test_adding_rounds_sequentially_succeeds`), `:55` (`test_adding_round_with_sequence_gap_raises_exception`), `:76` (`test_adding_duplicate_round_number_raises_exception`), `:96` (`test_empty_selection_process_fails_validation`) | Tested (Integration + Backend API E2E) |
| **4. Moderation Visibility Guard** | `backend/tests/test_business_rule_3_moderation_visibility.py:54` (`test_new_submission_starts_in_pending_status_and_is_hidden`), `:62` (`test_moderator_approval_publishes_submission`), `:81` (`test_urgent_report_quarantines_content_to_under_review`), `:105` (`test_non_urgent_report_marks_as_reported_retaining_public_visibility`); `backend/tests/test_architectural_decision_3_content_revisions.py:48,73`; `backend/tests/test_invariant_anti_self_approval.py:56,75,96,115` | Tested (Integration) |
| **5. Identity Whitelist Isolation** | `backend/tests/test_business_rule_4_identity_whitelist.py:14` (`test_public_author_serializer_whitelists_only_pseudonym_and_affiliation`), `:43` (`test_alumni_qualification_affiliation_label`); `backend/tests/test_user_profile.py:117` (`test_profile_endpoint_privacy_and_one_time_patch`), `:158` (`test_reveal_identity_requires_confirmed_name`) | Tested (Integration) |

## 2. One Weak Test and Why

- **Weak Test:** `backend/tests/test_business_rule_4_identity_whitelist.py:14-41` (`test_public_author_serializer_whitelists_only_pseudonym_and_affiliation`)
- **Why It Is Weak:** It only instantiates `PublicAuthorSerializer` directly in memory on a `User` object and checks `serializer.data.keys()`. It does not test an actual HTTP `GET /api/v1/experiences/` or `GET /api/v1/reviews/` response, so if an API view accidentally used a different serializer or leaked `email` in a nested field, this test would still pass.
- **How to Improve:** Assert against the live DRF API view response (`client.get('/api/v1/experiences/')`) that no private fields (`email`, `google_sub`, `student_id`) appear anywhere in the JSON payload.

## 3. Latest Execution Results (Fresh Run: `2026-12-09`)

- **Backend (`cd backend; SECRET_KEY=x DJANGO_DEBUG=1 .\.venv\Scripts\python.exe -m pytest -q`):** **80 / 80 passed** (`Python 3.13.14`, `Django 6.1.4`, `pytest 9.2.0`, isolated SQLite `:memory:`).
- **Django System Check (`manage.py check`):** **0 issues**.
- **Frontend (`cd frontend; npm run test`):** **8 test files, 18 / 18 passed**.
- **TypeScript (`npm run typecheck`):** **0 errors**.
- **Vite Production Build (`npm run build`):** **Passed**.

## 4. Testing Limitations

1. Backend tests run against isolated SQLite `:memory:`, not live Neon PostgreSQL.
2. No Playwright/Cypress browser E2E suite is executed.
3. Code coverage percentage is not measured.
4. External Google `verify_oauth2_token` and Brevo HTTPS `urlopen` calls are stubbed/mocked.
