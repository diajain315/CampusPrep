# Ubiquitous Language — CampusPrep (IT643)

## 2. Terminology Table & Code Mapping

| Term | Definition | Aliases to avoid | Named in code at |
| :--- | :--- | :--- | :--- |
| **Company** | Persistent corporate employer conducting recruitment. | Recruiter, Org, Business, Firm | `backend/apps/companies/models.py:6` |
| **Campus Drive** | Discrete recruitment event by a Company for a Recruitment Cycle. | Placement Drive, Hiring Event, Visit, Job Fair | `backend/apps/drives/models.py:49` |
| **Recruitment Cycle** | Placement-season year pair (e.g., `2026–27`, `end_year=2027`). | Batch Year, Placement Season, Drive Year | `backend/apps/drives/models.py:8` |
| **Recruitment Lifecycle Status** | Operational state of a Campus Drive (`UPCOMING`, `ONGOING`, `COMPLETED`, `CANCELLED`). | Moderation Status, Visibility | `backend/apps/drives/models.py:55` |
| **Publication Status** | Moderation visibility state (`DRAFT`, `PENDING`, `CHANGES_REQUESTED`, `APPROVED`, `REPORTED`, `UNDER_REVIEW`, `REJECTED`, `REMOVED`). | Lifecycle Status, Stage | `backend/apps/common/enums.py:25` |
| **Job Role** | Specific employment position (`FULL_TIME`, `INTERNSHIP`, `PPO`) in a Campus Drive. | Job, Position, Vacancy, Designation | `backend/apps/drives/models.py:120` |
| **Selection Process** | Role-specific ordered progression of evaluation stages. | Hiring Pipeline, Workflow, Recruitment Flow | `backend/apps/drives/models.py:177` |
| **Selection Round** | Individual 1-based contiguous stage (`1..N`) in a Selection Process. | Stage, Step, Round (standalone) | `backend/apps/drives/models.py:184` |
| **Academic Programme** | Administrator-managed degree programme with configurable duration. | Degree, Course, Branch, Stream | `backend/apps/universities/models.py:4` |
| **Joining Batch** | 4-digit joining year derived from the numeric DAU `student_id` prefix. | Batch Year, Cohort Year | `backend/apps/users/models.py:55` |
| **Expected Graduation Year** | `joining_batch + academic_programme.duration_years` (or admin override). | Passout Year, Grad Year | `backend/apps/users/models.py:65` |
| **Recruitment Contribution Eligibility** | Server-side rule gating Interview Experience authoring by verification, onboarding, programme, graduation year, and participation. | Posting Permission, Drive Access | `backend/apps/experiences/eligibility.py:1` |
| **Interview Experience** | First-hand candidate account linked to a specific Job Role. | Review, Interview Review, Experience Post | `backend/apps/experiences/models.py:8` |
| **Company Review** | Workplace assessment submitted by an Alumni Contributor. | Feedback, Rating, Testimonial | `backend/apps/reviews/models.py` |
| **Preparation Resource** | Curated study link or guide (`PreparationResource`). | Material, Study Doc | `backend/apps/resources/models.py` |
| **Personal Workspace** | Private user area for `PreparationTask` checklists and `Bookmark` items. | Dashboard, Portal, User Home | `backend/apps/workspace/models.py` |
| **Preparation Task** | Private to-do item in a user's Personal Workspace. | Todo, Checklist Item | `backend/apps/workspace/models.py` |
| **Bookmark** | Private saved reference to a Company, Drive, or Resource. | Favorite, Star, Pin | `backend/apps/workspace/models.py` |
| **Anonymous Username** | Opaque `User.username` (`CampusExplorer_<hex>`) used as default public handle. | Real Name, Fake Name | `backend/apps/users/models.py:48` |
| **Identity Disclosure** | Per-contribution opt-in (`reveal_identity`) showing confirmed name and `student_id`. | Doxxing, Public Profile | `backend/apps/users/services.py:12` |
| **Content Revision** | Draft edit to an already-published record awaiting moderation before merge. | Edit, Update, Version | `backend/apps/moderation/models.py` |
| **Content Report** | User-submitted flag for inaccurate, abusive, or NDA-violating content. | Flag, Abuse Report, Ticket | `backend/apps/moderation/models.py` |
| **Alumni Qualification** | Moderator-reviewed `AlumniQualificationDeclaration` granting Company Review rights. | Alumni Form, Grad Verification | `backend/apps/users/models.py:80` |
| **Administrative Audit Log** | Immutable `AdminAuditLog` recording sensitive admin actions. | System Log, Mod Log | `backend/apps/users/models.py:115` |
| **Verified Contributor** | User who authenticated with a verified `@dau.ac.in` Google account. | DAU User, Verified Student | `backend/apps/users/models.py:22` |
| **Alumni Contributor** | Verified Contributor with an approved `AlumniQualificationDeclaration`. | Alum, Graduate, Ex-Student | `backend/apps/users/models.py:26` |
| **Moderator** | Privileged reviewer authorized to triage pending submissions and reports. | Reviewer, Approver | `backend/apps/users/models.py:30` |
| **Administrator** | Placement Cell Administrator or Super Administrator managing cycles, drives, and users. | Root, SysAdmin | `backend/apps/users/models.py:34` |

## Flagged Ambiguities Resolved
1. **Recruitment Lifecycle Status vs. Publication Status:** `CampusDrive.lifecycle_status` tracks real-world event progress (`UPCOMING`, `ONGOING`, `COMPLETED`, `CANCELLED`); `status` (`PublicationStatus`) tracks moderation visibility (`APPROVED`, `PENDING`, etc.).
2. **Recruitment Cycle vs. Joining Batch:** `RecruitmentCycle.end_year` is the placement-season end year (`2026–27` → `2027`); `joining_batch` is derived from the student's `student_id` prefix (`2023...` → `2023`).
3. **Company vs. Campus Drive:** Compensation (`total_ctc`, `base_salary`, `monthly_stipend`) belongs strictly to `JobRole` within a `CampusDrive`, never directly to `Company`.

## 3. Flagged Ambiguities
- Compensation (`ctc_package`, `base_salary`, `monthly_stipend`) belongs strictly to `JobRole` within a `CampusDrive`, never directly to `Company`.
