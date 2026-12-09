# Campus Placement Intelligence Platform (CampusPrep)

**Target Institution:** Dhirubhai Ambani University (DAU), Gandhinagar  
**Academic Context:** IT643 — Software Design and Testing  
**Architecture:** Monorepo (Django REST Framework Backend + React/TypeScript Frontend + Neon Serverless PostgreSQL)  
**Frontend Deployment (Vercel):** [https://campus-prep-two.vercel.app](https://campus-prep-two.vercel.app)
**Backend Deployment (Render):** [https://campusprep-9jai.onrender.com](https://campusprep-9jai.onrender.com)

---

## 1. Executive Summary & Problem Context

In university campus placement ecosystems, historical recruitment knowledge suffers from severe institutional memory decay. Each annual recruitment cycle, students repeat identical discovery research, while graduating seniors take valuable placement context with them.

**CampusPrep** is a student-driven placement intelligence platform designed to preserve and surface historical campus recruitment knowledge at Dhirubhai Ambani University.

### Product Boundary & Anti-Goals
* **Placement Intelligence & Preparation Platform:** Preserves historical recruitment cycles, company profiles, job roles, selection processes (ordered selection rounds), structured candidate interview logs, and alumni workplace reviews.
* **NOT an Applicant Tracking System (ATS):** Does not process corporate job applications, schedule candidate interviews, or manage resume submissions.
* **NOT a Placement Cell Replacement:** Complements university preparation and peer learning; does not replace the official university placement committee or corporate communications.

---

## 2. Technology Stack & Verified Versions

| Layer | Technology | Exact Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Backend Framework** | Django | `6.1.4` | Core application framework & ORM |
| **API Framework** | Django REST Framework | `3.18.3` | RESTful API endpoints & serialization |
| **Python Runtime** | Python (CPython) | `3.13.14` | Execution runtime |
| **Database Driver** | psycopg | `3.3.9` | High-performance PostgreSQL 3-tier driver |
| **Database** | Neon Serverless PostgreSQL | `18.6` | Cloud serverless database with connection pooling |
| **Frontend Framework** | React | `18.3.1` | Reactive UI component layer |
| **Language** | TypeScript | `5.6.3` | Static typing & domain contracts |
| **Build Tooling** | Vite | `6.4.5` | Fast HMR dev server & bundle pipeline |
| **Styling** | Tailwind CSS | `3.4.17` | Utility-first design tokens & responsive UI |
| **Icons** | Lucide React | `0.468.0` | Clean iconography |
| **Backend Testing** | pytest + pytest-django | `9.2.0` | Automated domain & invariant test suite (80 tests) |
| **Frontend Testing** | Vitest + React Testing Library | `2.1.9` | Automated component & integration test suite (18 tests) |

---

## 3. Repository Architecture & Directory Structure

```text
CampusPrep/
├── backend/                        # Django + DRF Application Server
│   ├── apps/
│   │   ├── common/                 # Base mixins, enums, exceptions, audit types
│   │   ├── universities/           # University profile & onboarding models
│   │   ├── companies/              # Curated companies & contributor proposals
│   │   ├── drives/                 # Campus drives, job roles, selection rounds
│   │   ├── experiences/            # Structured candidate interview logs & round details
│   │   ├── reviews/                # Alumni company reviews (JobRoleFamily, TenureBand)
│   │   ├── resources/              # Preparation resources (coding sheets, roadmaps)
│   │   ├── workspace/              # Personal workspace tasks & bookmarks
│   │   ├── moderation/             # Moderation queue, reports, and content revisions
│   │   └── users/                  # Custom User, Google Workspace sign-in, anonymous usernames
│   ├── config/                     # Django settings, WSGI/ASGI, root URL routing
│   ├── tests/                      # Automated test suites for business rules & invariants
│   ├── manage.py
│   └── requirements.txt
├── frontend/                       # React 18 + Vite + TypeScript Application
│   ├── src/
│   │   ├── components/             # Reusable design system (Button, Card, Badge, Modal, etc.)
│   │   ├── context/                # AuthContext (Django session restoration)
│   │   ├── features/               # Domain feature modules:
│   │   │   ├── authentication/     # Institutional email verification modal
│   │   │   ├── contributions/      # Experience, review, resource submission forms
│   │   │   ├── moderation/         # Staff moderation queue & revision diff triage
│   │   │   └── workspace/          # Personal workspace checklist & bookmarks
│   │   ├── fixtures/               # Curated DAU placement fixtures
│   │   ├── lib/api/                # API client boundary & data adapters
│   │   ├── routes/                 # Route views (Landing, Detail, Experiences, Workspace, etc.)
│   │   ├── test/                   # Vitest component & workflow test suites
│   │   └── types/                  # Strict TypeScript domain interfaces
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── DESIGN.md                       # IT643 architectural decisions, rules & boundaries
├── TESTING.md                      # IT643 test traceability matrix & execution results
├── UBIQUITOUS_LANGUAGE.md          # IT643 domain glossary & ubiquitous language mapping
├── neon.ts                         # Neon cloud database configuration
└── package.json                    # Root scripts & tooling dependencies
```

---

## 4. Core Business Rules & Invariants

The platform enforces five canonical business rules and key architectural invariants, verified through automated test suites:

| Rule # | Canonical Business Rule / Invariant | Implementation Mechanism | Automated Test Suite |
| :--- | :--- | :--- | :--- |
| **Rule 1** | **Institutional Verification Barrier** | Unverified accounts are strictly blocked from authoring campus intelligence. Access requires server-verified Google Workspace identity (`@dau.ac.in`). | `backend/tests/test_google_auth.py` |
| **Rule 2** | **Recruitment Contribution Eligibility** | Interview Experience authoring requires `@dau.ac.in` verification, academic onboarding, eligible `AcademicProgramme`, matching `ExpectedGraduationYear`, and `participation_confirmed`. | `backend/tests/test_eligibility_and_admin_auth.py` |
| **Rule 3** | **Selection Round Sequence Continuity** | Selection rounds within a role-specific `SelectionProcess` (per `JobRole`) must form a strictly contiguous `1..N` sequence without gaps or duplicates. | `backend/tests/test_business_rule_2_selection_rounds.py` |
| **Rule 4** | **Moderation Visibility Guard** | Public query feeds serialize content whose Publication Status is in `PUBLIC_VISIBLE_STATUSES` (`APPROVED` or `REPORTED`). `DRAFT`, `PENDING`, `UNDER_REVIEW`, `REJECTED`, or `REMOVED` are excluded. | `backend/tests/test_business_rule_3_moderation_visibility.py` |
| **Rule 5** | **Identity Whitelist Isolation** | Absolute zero public serialization of real names, institutional emails, or roll numbers. Public author signatures expose strictly `Anonymous Username` + `Affiliation Label` + `Recruitment Cycle`. | `backend/tests/test_business_rule_4_identity_whitelist.py` |
| **AD-3** | **Content Revision Traceability** | When editing published content, live records remain visible in `APPROVED` while an un-published `ContentRevision` draft undergoes moderator review before atomic merge. | `backend/tests/test_architectural_decision_3_content_revisions.py` |
| **Invariant** | **Anti-Self-Approval Invariant** | A Moderator or Administrator can never review, approve, reject, merge, or triage reports on any record they own across all models (`author_id`, `user_id`, or `proposer_id`). | `backend/tests/test_invariant_anti_self_approval.py` |
| **Invariant** | **Cross-Drive Round Invariant** | A selection round detail submitted within an interview experience must belong to the exact same campus drive as the parent experience. | `backend/tests/test_invariant_round_detail_same_drive.py` |
| **Guard** | **Automated Glossary Lint Guard** | AST/regex test that parses `UBIQUITOUS_LANGUAGE.md` Section 2 to ensure prohibited terminology aliases never enter code identifiers, UI labels, or doc prose. | `backend/tests/test_glossary_lint.py` |

---

## 5. Developer Quickstart Guide

### 5.1 Prerequisites
* **Python:** `3.13.x` (or `3.12+` compatible)
* **Node.js:** `v18.0.0+` (Node 24 tested)
* **npm:** `v9.0.0+`
* **Neon PostgreSQL:** Active cloud instance or local PostgreSQL 16+

### 5.2 Quickstart (5 Commands Total, Cross-Platform)

**Terminal 1 — Backend (Requires PostgreSQL or `DATABASE_URL` in `backend/.env`):**
```bash
# 1. Create venv, copy .env.example (set SECRET_KEY & DB credentials/DATABASE_URL), and install deps
cd backend && python -m venv .venv && cp .env.example .env && .venv/bin/python -m pip install -r requirements.txt  # Windows: .venv\Scripts\python

# 2. Run database migrations (requires local PostgreSQL or DATABASE_URL)
DJANGO_DEBUG=1 SECRET_KEY=dev-secret .venv/bin/python manage.py migrate

# 3. Start Django API server (http://127.0.0.1:8000/)
DJANGO_DEBUG=1 SECRET_KEY=dev-secret .venv/bin/python manage.py runserver
```

**Terminal 2 — Frontend (Starting From Repository Root):**
```bash
# 4. Install frontend dependencies
cd frontend && npm install

# 5. Start Vite dev server (http://localhost:5173/)
npm run dev
```
*Note: On Windows PowerShell, use `.venv\Scripts\python` instead of `.venv/bin/python` and `copy .env.example .env`. Set `GOOGLE_CLIENT_ID` in `backend/.env` and `VITE_GOOGLE_CLIENT_ID` in `frontend/.env` for Google Sign-In.*

---

## 6. Database & Cloud Configuration

The application uses **Neon Serverless PostgreSQL 18.6** with SSL encryption (`sslmode=require`).

### Dual-Endpoint Architecture
* **Pooled Endpoint (`DATABASE_URL`):** Utilizes PgBouncer connection pooling on port `5432` for low-latency, high-concurrency runtime queries:
  ```text
  postgresql://[user]:[password]@ep-fancy-union-b3dkw7pl-pooler.c-4.ap-southeast-1.aws.neon.tech/neondb?sslmode=require
  ```
* **Unpooled Compute Endpoint (`DATABASE_URL_UNPOOLED`):** Bypasses the connection pooler directly to compute nodes for executing DDL schema migrations:
  ```text
  postgresql://[user]:[password]@ep-fancy-union-b3dkw7pl.c-4.ap-southeast-1.aws.neon.tech/neondb?sslmode=require
  ```

---

## 7. Authentication and roles

Public browsing is available without signing in. Google Sign-In creates a Django session for verified DAU Workspace accounts. Serve `/api` from the frontend origin (Vite proxies it during development, Vercel proxies it in production). Cross-origin API access is disabled. Production requires `HTTPS`, `SECRET_KEY`, and `DJANGO_ALLOWED_HOSTS`. Set `DJANGO_DEBUG=1` only for local HTTP development.

1. **Public Visitor:** Unauthenticated guest; can browse published company profiles, campus drive timelines, interview experiences, and curated preparation resources.
2. **Registered User:** Authenticated user; can access their private Personal Workspace to manage preparation tasks and toggle bookmarks.
3. **Verified Contributor:** `@dau.ac.in` verified student; authorized to contribute campus drive details and author structured interview experiences under their Anonymous Username.
4. **Alumni Contributor:** Verified graduate with an approved `AlumniQualificationDeclaration`; qualified to submit company reviews with standardized `JobRoleFamily` and `TenureBand`.
5. **Moderator:** Privileged reviewer; authorized to access the Moderation Queue, approve/reject submissions, evaluate content reports, and merge revisions.
6. **Administrator:** System manager; manages university settings, seeds corporate company profiles, and assigns staff roles.

---

## 8. Verification & Test Commands

Every canonical business rule and user flow is backed by automated tests:

```bash
# Run all 80 backend pytest tests
cd backend
python -m pytest -v

# Run specific invariant suites
python -m pytest tests/test_invariant_anti_self_approval.py
python -m pytest tests/test_invariant_round_detail_same_drive.py
python -m pytest tests/test_glossary_lint.py

# Check for pending Django migrations
python manage.py makemigrations --check

# Run frontend Vitest test suite (18 tests)
cd ../frontend
npm run test

# Run frontend static typecheck
npm run typecheck

# Build frontend production bundle
npm run build
```

---

## 9. Production Deployment (Render + Vercel)

* **Backend (Render):** Deployed at `https://campusprep-9jai.onrender.com`.
* **Frontend (Vercel):** Configured via `frontend/vercel.json` to proxy `/api/*` requests to `https://campusprep-9jai.onrender.com/api/$1` (same-origin) with SPA fallback to `/index.html`.
* **Vercel Root Directory:** Set to `frontend` when importing the repository into Vercel.

---

## 10. Academic & Design Documentation

For in-depth architectural contracts and domain analysis, refer to:
* **[DESIGN.md](DESIGN.md):** Five primary business rules, three genuine design decisions, protected architecture boundary, and AI usage disclosure.
* **[TESTING.md](TESTING.md):** Five-rule traceability matrix, weak test identification, and verified execution results.
* **[UBIQUITOUS_LANGUAGE.md](UBIQUITOUS_LANGUAGE.md):** Canonical domain glossary, code mappings, domain relationships, and flagged ambiguities.
