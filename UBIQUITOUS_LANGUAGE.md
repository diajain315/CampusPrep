# Ubiquitous Language - CampusPrep (IT643)

**Repository:** `https://github.com/diajain315/CampusPrep`
**Authority:** Canonical Domain Glossary for CampusPrep (DAU)

---

## 1. Purpose & DDD Alignment

CampusPrep uses a **Ubiquitous Language** shared across domain models, pure-Python services, DRF serializers, TypeScript types, UI labels, and automated tests (`backend/tests/test_glossary_lint.py`). While CampusPrep is a modular Django monolith, consistent domain naming prevents ambiguity between students, Placement Cell Administrators, and developers.

---

## 2. Terminology Table & Code Mapping

| Term | Definition | Aliases to avoid | Named in code at |
| --- | --- | --- | --- |
| **User** | Authenticated account in CampusPrep (`@dau.ac.in` student, alumni, or staff). | Member, Account Holder | `backend/apps/users/models.py:9` |
| **Verified Contributor** | User authenticated with a verified `@dau.ac.in` Google Workspace account. | DAU User, Verified Student | `backend/apps/users/models.py:28` |
| **Alumni Contributor** | Verified Contributor with an approved `AlumniQualificationDeclaration`. | Alum, Graduate, Ex-Student | `backend/apps/users/models.py:32` |
| **Moderator** | Privileged reviewer authorized to triage pending submissions and reports. | Reviewer, Approver | `backend/apps/users/models.py:36` |
| **Administrator** | Placement Cell Administrator or Super Administrator managing cycles, drives, and users. | Root, SysAdmin | `backend/apps/users/models.py:40` |
| **Academic Programme** | Admin-managed degree programme (e.g., B.Tech ICT) with configurable `duration_years`. | Degree, Course, Branch, Stream | `backend/apps/universities/models.py:4` |
| **Academic Onboarding** | One-time profile setup capturing `AcademicProgramme` and `ExpectedGraduationYear`. | Profile Setup | `backend/apps/users/models.py:26` |
| **Joining Batch** | 4-digit joining year derived from the numeric DAU `student_id` prefix. | Batch Year, Cohort Year | `backend/apps/users/models.py:65` |
| **Expected Graduation Year** | `joining_batch + academic_programme.duration_years` (or admin override). | Passout Year, Grad Year | `backend/apps/users/models.py:75` |
| **Company** | Persistent corporate employer conducting campus recruitment. | Recruiter, Org, Business, Firm | `backend/apps/companies/models.py:6` |
| **Recruitment Cycle** | Placement-season year pair (e.g., `2026-27`, `end_year=2027`). | Placement Season, Drive Year | `backend/apps/drives/models.py:8` |
| **Campus Drive** | Discrete recruitment event by a `Company` for a `RecruitmentCycle`. | Placement Drive, Hiring Event, Job Fair | `backend/apps/drives/models.py:48` |
| **Job Role** | Specific employment position (`FULL_TIME`, `INTERNSHIP`, `PPO`) in a `CampusDrive`. | Job, Position, Vacancy, Designation | `backend/apps/drives/models.py:120` |
| **Selection Process** | Role-specific ordered progression of evaluation stages (`OneToOneField(JobRole)`). | Hiring Pipeline, Workflow | `backend/apps/drives/models.py:177` |
| **Selection Round** | Individual 1-based contiguous stage (`1..N`) in a `SelectionProcess`. | Stage, Step, Round (standalone) | `backend/apps/drives/models.py:184` |
| **Recruitment Contribution Eligibility** | Server-side 5-gate rule gating `InterviewExperience` authoring. | Posting Permission, Drive Access | `backend/apps/experiences/eligibility.py:1` |
| **Interview Experience** | First-hand candidate account linked to a specific `JobRole` with `participation_confirmed`. | Interview Review, Experience Post | `backend/apps/experiences/models.py:8` |
| **Company Review** | Workplace assessment submitted by an `AlumniContributor`. | Feedback, Testimonial | `backend/apps/reviews/models.py:10` |
| **Preparation Resource** | Curated study link or guide (`PreparationResource`). | Material, Study Doc | `backend/apps/resources/models.py:6` |
| **Publication Status** | Moderation visibility state (`DRAFT`, `PENDING`, `CHANGES_REQUESTED`, `APPROVED`, `REPORTED`, `UNDER_REVIEW`, `REJECTED`, `REMOVED`). | Lifecycle Status, Stage | `backend/apps/common/enums.py:25` |
| **Content Revision** | Draft edit to an already-published record awaiting moderation before merge. | Edit, Update, Version | `backend/apps/moderation/models.py:110` |
| **Content Report** | User-submitted flag for inaccurate, abusive, or NDA-violating content. | Flag, Abuse Report, Ticket | `backend/apps/moderation/models.py:14` |
| **Anonymous Username** | Opaque `User.username` (`CampusExplorer_<hex>`) used as default public handle. | Fake Name, Masked ID, Stable Pseudonym | `backend/apps/users/models.py:47` |
| **Identity Disclosure** | Per-contribution opt-in (`reveal_identity`) showing confirmed name and `student_id`. | Doxxing, Public Profile | `backend/apps/users/services.py:13` |
| **Personal Workspace** | Private user area for `PreparationTask` checklists and `Bookmark` items. | Dashboard, Portal | `backend/apps/workspace/models.py:6` |
| **Preparation Task** | Private to-do item in a user's `PersonalWorkspace` with optional `EmailReminder`. | Todo, Checklist Item | `backend/apps/workspace/models.py:6` |
| **Email Reminder** | Transactional reminder email dispatched via Brevo HTTPS backend for due tasks. | Notification | `backend/apps/workspace/reminders.py:39` |
| **Admin Audit Log** | Immutable `AdminAuditLog` record of sensitive admin actions. | System Log, Mod Log | `backend/apps/users/models.py:133` |

---

## 4. Domain Relationships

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

## 3. Flagged Ambiguities

1. **Company vs. Campus Drive:** `Company` is the persistent corporate entity; `CampusDrive` is a time-bound event for a `(Company, RecruitmentCycle)`. Compensation (`total_ctc`, `base_salary`, `monthly_stipend`) belongs strictly to `JobRole` within a `CampusDrive` (**`JobRole` wins**).
2. **Job Role vs. Selection Process vs. Selection Round:** A `CampusDrive` has multiple `JobRole`s (`FULL_TIME`, `INTERNSHIP`, `PPO`); each `JobRole` owns one `SelectionProcess`, which contains contiguous `1..N` `SelectionRound`s (**distinct entities win**).
3. **Recruitment Cycle vs. Joining Batch vs. Expected Graduation Year:** `RecruitmentCycle.end_year` is the placement-season end year (`2026-27` -> `2027`); `joining_batch` is derived from `student_id` prefix; `expected_graduation_year = joining_batch + duration_years` (**`RecruitmentCycle` for drives, `ExpectedGraduationYear` for students**).
4. **Authentication vs. Authorization vs. Recruitment Contribution Eligibility:** Google `@dau.ac.in` sign-in grants `Verified Contributor` status, but authoring an `InterviewExperience` additionally requires passing all 5 gates in `check_recruitment_contribution_eligibility` (**eligibility service wins**).
5. **Content Report vs. Content Revision:** `ContentReport` flags existing content for triage; `ContentRevision` is an author's draft edit to an already-published record (**distinct models win**).
6. **Anonymous Username vs. Disclosed Identity:** Public attribution defaults to `User.username` (`CampusExplorer_<hex>`); actual name + `student_id` are only shown when `reveal_identity=True` after `Name Confirmation` (**`Anonymous Username` wins by default**).
7. **Personal Workspace vs. Preparation Resource:** `PreparationTask` and `Bookmark` are private to the owning `User`; `PreparationResource` is a public, community-reportable catalog (**distinct scopes win**).
