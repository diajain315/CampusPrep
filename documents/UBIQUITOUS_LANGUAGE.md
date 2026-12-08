# Ubiquitous Language â€” CampusPrep (IT643)

**Repository:** `https://github.com/diajain315/CampusPrep`
**Authority:** Canonical Domain Glossary for CampusPrep (DAU)

---

## 1. Purpose & DDD Alignment

CampusPrep uses a **Ubiquitous Language** shared across domain models, pure-Python services, DRF serializers, TypeScript types, UI labels, and automated tests (`backend/tests/test_glossary_lint.py`). While CampusPrep is a modular Django monolith (not full tactical DDD with aggregates/event sourcing), consistent domain naming prevents ambiguity between students, Placement Cell Administrators, and developers.

---

## 2. Terminology Table & Code Mapping

| Term | CampusPrep Business Definition | Aliases to Avoid | Named in Code At |
| :--- | :--- | :--- | :--- |
| **User** | Authenticated account in CampusPrep (`@dau.ac.in` student, alumni, or staff). | Member, Account Holder | `backend/apps/users/models.py` (`User`) |
| **Verified Contributor** | User authenticated with a verified `@dau.ac.in` Google Workspace account. | DAU User, Verified Student | `backend/apps/users/models.py` (`is_verified_contributor`) |
| **Academic Programme** | Admin-managed degree programme (e.g., B.Tech ICT) with configurable `duration_years`. | Degree, Course, Branch, Stream | `backend/apps/universities/models.py` (`AcademicProgramme`) |
| **Academic Onboarding** | One-time profile setup capturing `AcademicProgramme` and `ExpectedGraduationYear`. | Profile Setup | `backend/apps/users/models.py` (`academic_onboarding_completed_at`) |
| **Joining Batch** | 4-digit joining year derived from the numeric DAU `student_id` prefix. | Batch Year, Cohort Year | `backend/apps/users/models.py` (`joining_batch`) |
| **Expected Graduation Year** | `joining_batch + academic_programme.duration_years` (or admin override). | Passout Year, Grad Year | `backend/apps/users/models.py` (`expected_graduation_year`) |
| **Student ID** | Numeric DAU student identifier extracted from `@dau.ac.in` email local-part. | Roll Number | `backend/apps/users/google_auth.py:37` (`student_id`) |
| **Company** | Persistent corporate employer conducting campus recruitment. | Recruiter, Org, Business, Firm | `backend/apps/companies/models.py` (`Company`) |
| **Recruitment Cycle** | Placement-season year pair (e.g., `2026â€“27`, `end_year=2027`). | Placement Season, Drive Year | `backend/apps/drives/models.py` (`RecruitmentCycle`) |
| **Campus Drive** | Discrete recruitment event by a `Company` for a `RecruitmentCycle`. | Placement Drive, Hiring Event, Job Fair | `backend/apps/drives/models.py` (`CampusDrive`) |
| **Job Role** | Specific employment position (`FULL_TIME`, `INTERNSHIP`, `PPO`) in a `CampusDrive`. | Job, Position, Vacancy, Designation | `backend/apps/drives/models.py` (`JobRole`) |
| **Selection Process** | Role-specific ordered progression of evaluation stages (`OneToOneField(JobRole)`). | Hiring Pipeline, Workflow | `backend/apps/drives/models.py` (`SelectionProcess`) |
| **Selection Round** | Individual 1-based contiguous stage (`1..N`) in a `SelectionProcess`. | Stage, Step, Round (standalone) | `backend/apps/drives/models.py` (`SelectionRound`) |
| **Recruitment Contribution Eligibility** | Server-side 5-gate rule gating `InterviewExperience` authoring. | Posting Permission, Drive Access | `backend/apps/experiences/eligibility.py:1` |
| **Interview Experience** | First-hand candidate account linked to a specific `JobRole` with `participation_confirmed`. | Interview Review, Experience Post | `backend/apps/experiences/models.py` (`InterviewExperience`) |
| **Company Review** | Workplace assessment submitted by an `AlumniContributor`. | Feedback, Testimonial | `backend/apps/reviews/models.py` (`CompanyReview`) |
| **Preparation Resource** | Curated study link or guide (`PreparationResource`). | Material, Study Doc | `backend/apps/resources/models.py` (`PreparationResource`) |
| **Publication Status** | Moderation visibility state (`DRAFT`, `PENDING`, `CHANGES_REQUESTED`, `APPROVED`, `REPORTED`, `UNDER_REVIEW`, `REJECTED`, `REMOVED`). | Lifecycle Status, Stage | `backend/apps/common/enums.py` (`PublicationStatus`) |
| **Content Revision** | Draft edit to an already-published record awaiting moderation before merge. | Edit, Update, Version | `backend/apps/moderation/models.py` (`ContentRevision`) |
| **Content Report** | User-submitted flag for inaccurate, abusive, or NDA-violating content. | Flag, Abuse Report, Ticket | `backend/apps/moderation/models.py` (`ContentReport`) |
| **Anti-Self-Approval** | Invariant preventing moderators/admins from reviewing or resolving their own records. | Self Review, Self Triage | `backend/apps/moderation/services.py` (`resolve_record_owner_id`) |
| **Anonymous Username** | Opaque `User.username` (`CampusExplorer_<hex>`) used as default public handle. | Fake Name, Masked ID | `backend/apps/users/models.py` (`username`) |
| **Identity Disclosure** | Per-contribution opt-in (`reveal_identity`) showing confirmed name and `student_id`. | Doxxing, Public Profile | `backend/apps/users/services.py:13` (`set_identity_visibility`) |
| **Name Confirmation** | Atomic one-time self-service name update (`name_updated_at`). | Profile Rename | `backend/apps/users/services.py:34` (`update_user_name_once`) |
| **Personal Workspace** | Private user area for `PreparationTask` checklists and `Bookmark` items. | Dashboard, Portal | `backend/apps/workspace/models.py` |
| **Preparation Task** | Private to-do item in a user's `PersonalWorkspace` with optional `EmailReminder`. | Todo, Checklist Item | `backend/apps/workspace/models.py` (`PreparationTask`) |
| **Email Reminder** | Transactional reminder email dispatched via Brevo HTTPS backend for due tasks. | Notification | `backend/apps/workspace/reminders.py` |
| **Admin Audit Log** | Immutable `AdminAuditLog` / `audit_logger` record of sensitive admin actions. | System Log, Mod Log | `backend/apps/users/services.py:10,70` |

---

## 3. Flagged Ambiguities & Domain Relationships

```mermaid
erDiagram
    Company ||--o{ CampusDrive : "hosts"
    RecruitmentCycle ||--o{ CampusDrive : "scopes"
    CampusDrive ||--o{ JobRole : "offers"
    JobRole ||--|| SelectionProcess : "defines"
    SelectionProcess ||--o{ SelectionRound : "orders (1..N)"
    JobRole ||--o{ InterviewExperience : "receives"
    User ||--o{ InterviewExperience : "authors"
    User ||--o{ PreparationTask : "owns"
    User ||--o{ Bookmark : "saves"
```

---

## 4. Resolved Domain Ambiguities

1. **Company vs. Campus Drive:** `Company` is the persistent corporate entity; `CampusDrive` is a time-bound event for a `(Company, RecruitmentCycle)`. Compensation (`total_ctc`, `base_salary`, `monthly_stipend`) belongs strictly to `JobRole` within a `CampusDrive`.
2. **Job Role vs. Selection Process vs. Selection Round:** A `CampusDrive` has multiple `JobRole`s (`FULL_TIME`, `INTERNSHIP`, `PPO`); each `JobRole` owns one `SelectionProcess`, which contains contiguous `1..N` `SelectionRound`s.
3. **Recruitment Cycle vs. Expected Graduation Year vs. Joining Batch:** `RecruitmentCycle.end_year` is the placement-season end year (`2026â€“27` â†’ `2027`); `joining_batch` is derived from `student_id` prefix; `expected_graduation_year = joining_batch + duration_years`.
4. **Authentication vs. Contribution Eligibility:** Google `@dau.ac.in` sign-in grants `Verified Contributor` status, but authoring an `InterviewExperience` additionally requires passing all 5 gates in `check_recruitment_contribution_eligibility`.
5. **Anonymous Username vs. Actual Name:** Public attribution defaults to `User.username` (`CampusExplorer_<hex>`); actual name + `student_id` are only shown when `reveal_identity=True` after `Name Confirmation`.
6. **Personal Workspace vs. Public Preparation Resources:** `PreparationTask` and `Bookmark` are private to the owning `User`; `PreparationResource` is a public, community-reportable catalog.
