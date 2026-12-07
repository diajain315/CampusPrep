from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.common.enums import (
    CandidateOutcome,
    DeclarationStatus,
    Difficulty,
    JobRoleFamily,
    PublicationStatus,
    ReportReason,
    ReportSeverity,
    RoundType,
    TenureBand,
)
from apps.companies.models import Company, CompanyProposal
from apps.drives.models import (
    CampusDrive,
    JobRole,
    RecruitmentCycle,
    SelectionProcess,
    SelectionRound,
)
from apps.experiences.models import InterviewExperience, RoundInterviewDetail
from apps.moderation.models import ContentReport
from apps.resources.models import PreparationResource
from apps.reviews.models import CompanyReview
from apps.universities.models import AcademicProgramme
from apps.users.models import AlumniQualificationDeclaration, User
from apps.workspace.models import PreparationTask


class Command(BaseCommand):
    """Populate realistic DAU campus placement data without duplicating existing rows."""

    help = "Seeds sample DAU programmes, cycles, companies, drives, rounds, experiences, reviews, and resources."

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()

        # 1. Academic Programmes
        btech, _ = AcademicProgramme.objects.get_or_create(
            code="BTECH_ICT",
            defaults={
                "name": "B.Tech ICT",
                "duration_years": 4,
                "degree_level": "UNDERGRADUATE",
                "is_active": True,
            },
        )
        btech_cs, _ = AcademicProgramme.objects.get_or_create(
            code="BTECH_ICT_CS",
            defaults={
                "name": "B.Tech ICT (CS Minor)",
                "duration_years": 4,
                "degree_level": "UNDERGRADUATE",
                "is_active": True,
            },
        )
        msc_it, _ = AcademicProgramme.objects.get_or_create(
            code="IT",
            defaults={
                "name": "MSc",
                "duration_years": 2,
                "degree_level": "POSTGRADUATE",
                "is_active": True,
            },
        )
        mtech, _ = AcademicProgramme.objects.get_or_create(
            code="MTECH_ICT",
            defaults={
                "name": "M.Tech ICT",
                "duration_years": 2,
                "degree_level": "POSTGRADUATE",
                "is_active": True,
            },
        )

        # 2. Recruitment Cycles
        cycle_2027 = RecruitmentCycle.objects.filter(is_current=True).first()
        if not cycle_2027:
            cycle_2027, _ = RecruitmentCycle.objects.get_or_create(
                label="2026–27",
                defaults={
                    "start_year": 2026,
                    "end_year": 2027,
                    "is_current": True,
                    "lifecycle_status": "UPCOMING",
                },
            )
        cycle_2026, _ = RecruitmentCycle.objects.get_or_create(
            label="2025–26",
            defaults={
                "start_year": 2025,
                "end_year": 2026,
                "is_current": False,
                "lifecycle_status": "COMPLETED",
            },
        )
        cycle_2025, _ = RecruitmentCycle.objects.get_or_create(
            label="2024–25",
            defaults={
                "start_year": 2024,
                "end_year": 2025,
                "is_current": False,
                "lifecycle_status": "COMPLETED",
            },
        )

        # 3. Sample Contributor & Alumni Users
        student_user, _ = User.objects.get_or_create(
            email="202201104@dau.ac.in",
            defaults={
                "google_sub": "seed-dau-student-202201104",
                "is_verified_contributor": True,
                "academic_programme": btech,
                "academic_onboarding_completed_at": now,
            },
        )
        student_user2, _ = User.objects.get_or_create(
            email="202201089@dau.ac.in",
            defaults={
                "google_sub": "seed-dau-student-202201089",
                "is_verified_contributor": True,
                "academic_programme": btech_cs,
                "academic_onboarding_completed_at": now,
            },
        )
        alumni_user, _ = User.objects.get_or_create(
            email="202001042@dau.ac.in",
            defaults={
                "google_sub": "seed-dau-alumni-202001042",
                "is_verified_contributor": True,
                "is_alumni_qualified": True,
                "academic_programme": btech,
                "academic_onboarding_completed_at": now,
            },
        )
        AlumniQualificationDeclaration.objects.get_or_create(
            user=alumni_user,
            employer_name="Sprinklr",
            defaults={
                "graduation_year": 2024,
                "degree_program": "B.Tech ICT",
                "job_title": "Product Engineer",
                "start_date": date(2024, 7, 1),
                "is_current": True,
                "declaration_status": DeclarationStatus.APPROVED,
            },
        )

        # 4. Companies
        companies_spec = [
            {
                "name": "Sprinklr",
                "industry": "Enterprise Software & CXM",
                "website": "https://www.sprinklr.com",
                "headquarters": "New York / Gurugram & Bengaluru",
                "overview": "Unified customer experience management platform hiring for backend, distributed systems, and product engineering roles.",
            },
            {
                "name": "Morgan Stanley",
                "industry": "Investment Banking & FinTech",
                "website": "https://www.morganstanley.com",
                "headquarters": "New York / Mumbai & Bengaluru",
                "overview": "Global financial services firm whose Technology division builds low-latency trading, risk, and enterprise platforms.",
            },
            {
                "name": "Oracle",
                "industry": "Cloud Infrastructure & Databases",
                "website": "https://www.oracle.com",
                "headquarters": "Austin / Bengaluru & Hyderabad",
                "overview": "Enterprise cloud and database engineering leader hiring across OCI, Server Tech, and Applications teams.",
            },
            {
                "name": "Crest Data Systems",
                "industry": "Data Analytics & Cybersecurity",
                "website": "https://www.crestdatasys.com",
                "headquarters": "Ahmedabad & San Jose",
                "overview": "Frequent DAU hiring partner specializing in cloud security, DevOps automation, and observability integrations.",
            },
            {
                "name": "Amazon",
                "industry": "E-commerce & Cloud Computing",
                "website": "https://www.amazon.jobs",
                "headquarters": "Seattle / Hyderabad & Bengaluru",
                "overview": "Global technology company hiring SDE interns and full-time engineers across AWS and retail systems.",
            },
            {
                "name": "TCS Digital",
                "industry": "IT Consulting & Engineering",
                "website": "https://www.tcs.com",
                "headquarters": "Mumbai, India",
                "overview": "Digital engineering cohort focused on cloud-native applications, data pipelines, and applied AI.",
            },
        ]

        companies = {}
        for spec in companies_spec:
            comp, _ = Company.objects.get_or_create(name=spec["name"], defaults=spec)
            companies[spec["name"]] = comp

        # 5. Campus Drives, Job Roles & Selection Rounds
        drives_spec = [
            {
                "company": companies["Sprinklr"],
                "cycle": cycle_2026,
                "year": 2026,
                "drive_title": "Full-Time & PPO Drive",
                "lifecycle": "COMPLETED",
                "eligibility": "CPI >= 7.5 across B.Tech ICT and M.Tech ICT; zero active backlogs.",
                "roles": [
                    {
                        "title": "Product Engineer",
                        "role_type": "FULL_TIME",
                        "total_ctc": Decimal("3000000.00"),
                        "base_salary": Decimal("1800000.00"),
                        "job_location": "Gurugram / Bengaluru",
                        "programmes": [btech, btech_cs, mtech],
                        "years": [2026],
                        "rounds": [
                            (1, "Online Coding Assessment", RoundType.ONLINE_ASSESSMENT, Difficulty.HARD, 90, "3 DSA problems on HackerEarth (Graphs, DP, Segment Trees)."),
                            (2, "Technical Interview 1", RoundType.TECHNICAL_INTERVIEW, Difficulty.HARD, 60, "Live DSA problem solving and Java/C++ internals."),
                            (3, "Technical Interview 2", RoundType.TECHNICAL_INTERVIEW, Difficulty.HARD, 60, "Low-level design, DBMS indexing, and project deep dive."),
                            (4, "Culture & HR Round", RoundType.HR_INTERVIEW, Difficulty.MEDIUM, 30, "Engineering ownership, teamwork, and Sprinklr values."),
                        ],
                    }
                ],
            },
            {
                "company": companies["Morgan Stanley"],
                "cycle": cycle_2026,
                "year": 2026,
                "drive_title": "Technology Analyst Drive",
                "lifecycle": "COMPLETED",
                "eligibility": "CPI >= 7.0; B.Tech ICT & M.Sc. IT eligible.",
                "roles": [
                    {
                        "title": "Technology Analyst",
                        "role_type": "FULL_TIME",
                        "total_ctc": Decimal("2950000.00"),
                        "base_salary": Decimal("1750000.00"),
                        "job_location": "Mumbai / Bengaluru",
                        "programmes": [btech, btech_cs, msc_it],
                        "years": [2026],
                        "rounds": [
                            (1, "Aptitude & Coding Test", RoundType.ONLINE_ASSESSMENT, Difficulty.MEDIUM, 105, "2 coding problems + CS fundamentals & debugging MCQs."),
                            (2, "Technical Interview", RoundType.TECHNICAL_INTERVIEW, Difficulty.HARD, 60, "OOP design, OS concurrency, SQL queries, and DSA."),
                            (3, "Pro-fit & HR Round", RoundType.HR_INTERVIEW, Difficulty.MEDIUM, 45, "Scenario-based ethics, team conflict, and system design basics."),
                        ],
                    },
                    {
                        "title": "Summer Technology Intern",
                        "role_type": "INTERNSHIP",
                        "monthly_stipend": Decimal("87000.00"),
                        "job_location": "Mumbai",
                        "programmes": [btech, btech_cs],
                        "years": [2027],
                        "rounds": [
                            (1, "Online Assessment", RoundType.ONLINE_ASSESSMENT, Difficulty.MEDIUM, 90, "Debugging + 2 DSA questions + core CS MCQs."),
                            (2, "Technical & HR Interview", RoundType.HYBRID, Difficulty.MEDIUM, 50, "Data structures, projects, and behavioural fit."),
                        ],
                    },
                ],
            },
            {
                "company": companies["Oracle"],
                "cycle": cycle_2026,
                "year": 2026,
                "drive_title": "Server Tech & OCI",
                "lifecycle": "COMPLETED",
                "eligibility": "CPI >= 7.0 with strong OS, DBMS, and C++/Java background.",
                "roles": [
                    {
                        "title": "Member of Technical Staff (OCI)",
                        "role_type": "FULL_TIME",
                        "total_ctc": Decimal("2400000.00"),
                        "base_salary": Decimal("1600000.00"),
                        "job_location": "Bengaluru / Hyderabad",
                        "programmes": [btech, btech_cs, mtech],
                        "years": [2026],
                        "rounds": [
                            (1, "Oracle Aptitude & CS Test", RoundType.ONLINE_ASSESSMENT, Difficulty.MEDIUM, 90, "MCQs on OS, DBMS, Networking, and 2 coding tasks."),
                            (2, "Technical Round 1", RoundType.TECHNICAL_INTERVIEW, Difficulty.MEDIUM, 45, "Linked lists, trees, and SQL joins/normalization."),
                            (3, "Technical Round 2", RoundType.TECHNICAL_INTERVIEW, Difficulty.HARD, 60, "Operating systems scheduling, deadlocks, and system design."),
                        ],
                    }
                ],
            },
            {
                "company": companies["Crest Data Systems"],
                "cycle": cycle_2027,
                "year": 2027,
                "drive_title": "Early Campus Hiring",
                "lifecycle": "UPCOMING",
                "eligibility": "CPI >= 6.5; open to B.Tech ICT and M.Sc. IT.",
                "roles": [
                    {
                        "title": "Software Engineer (Cloud & Security)",
                        "role_type": "FULL_TIME",
                        "total_ctc": Decimal("1150000.00"),
                        "base_salary": Decimal("950000.00"),
                        "job_location": "Ahmedabad",
                        "programmes": [btech, btech_cs, msc_it],
                        "years": [2027],
                        "rounds": [
                            (1, "Coding & Python/Networking Test", RoundType.CODING_TEST, Difficulty.MEDIUM, 75, "Medium DSA + REST APIs, Linux, and Networking fundamentals."),
                            (2, "Technical Discussion", RoundType.TECHNICAL_INTERVIEW, Difficulty.MEDIUM, 45, "Live coding, project architecture, and Python/Go basics."),
                            (3, "HR & Culture Fit", RoundType.HR_INTERVIEW, Difficulty.EASY, 25, "Relocation, growth goals, and internship background."),
                        ],
                    }
                ],
            },
            {
                "company": companies["Amazon"],
                "cycle": cycle_2025,
                "year": 2025,
                "drive_title": "SDE-1 & 6M Intern",
                "lifecycle": "COMPLETED",
                "eligibility": "CPI >= 6.5 across B.Tech and M.Tech cohorts.",
                "roles": [
                    {
                        "title": "Software Development Engineer Intern",
                        "role_type": "INTERNSHIP",
                        "monthly_stipend": Decimal("110000.00"),
                        "job_location": "Hyderabad / Bengaluru",
                        "programmes": [btech, btech_cs, mtech],
                        "years": [2026],
                        "rounds": [
                            (1, "Online Assessment", RoundType.ONLINE_ASSESSMENT, Difficulty.HARD, 105, "2 DSA questions + Amazon Leadership Principles workstyle simulation."),
                            (2, "Technical Interview 1", RoundType.TECHNICAL_INTERVIEW, Difficulty.HARD, 60, "2 live DSA coding questions + Leadership Principles."),
                            (3, "Bar Raiser / Tech 2", RoundType.TECHNICAL_INTERVIEW, Difficulty.HARD, 60, "Graphs/DP problem solving and ownership scenarios."),
                        ],
                    }
                ],
            },
            {
                "company": companies["TCS Digital"],
                "cycle": cycle_2026,
                "year": 2026,
                "drive_title": "Digital Hiring",
                "lifecycle": "COMPLETED",
                "eligibility": "CPI >= 6.0; max 1 active backlog cleared before joining.",
                "roles": [
                    {
                        "title": "Systems Engineer (Digital)",
                        "role_type": "FULL_TIME",
                        "total_ctc": Decimal("750000.00"),
                        "base_salary": Decimal("700000.00"),
                        "job_location": "Gandhinagar / Pune",
                        "programmes": [btech, msc_it],
                        "years": [2026],
                        "rounds": [
                            (1, "NQT Advanced Coding", RoundType.ONLINE_ASSESSMENT, Difficulty.EASY, 120, "Numerical ability + 2 coding problems (strings/arrays)."),
                            (2, "Technical + HR Panel", RoundType.HYBRID, Difficulty.EASY, 35, "Resume walkthrough, SQL basics, and relocation readiness."),
                        ],
                    }
                ],
            },
        ]

        role_lookup = {}
        rounds_lookup = {}

        for d_spec in drives_spec:
            drive, _ = CampusDrive.objects.get_or_create(
                company=d_spec["company"],
                recruitment_year=d_spec["year"],
                drive_title=d_spec["drive_title"],
                defaults={
                    "recruitment_cycle": d_spec["cycle"],
                    "author": student_user,
                    "eligibility_summary": d_spec["eligibility"],
                    "status": PublicationStatus.APPROVED,
                    "lifecycle_status": d_spec["lifecycle"],
                },
            )
            for r_spec in d_spec["roles"]:
                jr, created = JobRole.objects.get_or_create(
                    campus_drive=drive,
                    title=r_spec["title"],
                    defaults={
                        "role_type": r_spec["role_type"],
                        "total_ctc": r_spec.get("total_ctc"),
                        "base_salary": r_spec.get("base_salary"),
                        "monthly_stipend": r_spec.get("monthly_stipend"),
                        "job_location": r_spec["job_location"],
                    },
                )
                if created:
                    jr.eligible_programmes.set(r_spec["programmes"])
                    jr.eligible_graduation_years = r_spec["years"]
                    jr.save()

                sp, _ = SelectionProcess.objects.get_or_create(job_role=jr)
                role_key = f"{d_spec['company'].name}::{r_spec['title']}"
                role_lookup[role_key] = jr
                rounds_lookup[role_key] = {}

                for num, name, rtype, diff, dur, desc in r_spec["rounds"]:
                    rnd, _ = SelectionRound.objects.get_or_create(
                        selection_process=sp,
                        round_number=num,
                        defaults={
                            "name": name,
                            "round_type": rtype,
                            "difficulty": diff,
                            "duration_minutes": dur,
                            "description": desc,
                        },
                    )
                    rounds_lookup[role_key][num] = rnd

        # 6. Interview Experiences + Round Details
        experiences_spec = [
            {
                "role_key": "Sprinklr::Product Engineer",
                "author": student_user,
                "outcome": CandidateOutcome.OFFERED,
                "overall": "Challenging but fair DSA-heavy process. Rounds tested clean optimal code and edge-case thinking under time pressure.",
                "advice": "Practice trees, graphs, and DP on Codeforces/LeetCode Medium-Hard. Be ready to explain database indexing choices on your resume projects.",
                "status": PublicationStatus.APPROVED,
                "details": [
                    (1, "Find shortest path with k ticket discounts; count subarrays with bounded XOR; tree DP diameter variant.", "Graphs, Dynamic Programming, Bit Manipulation", "Used Dijkstra with state (node, tickets_left) and prefix XOR trie.", "Solve the easier problem in 15 mins first to leave time for the graph DP."),
                    (2, "Design an LRU Cache with O(1) TTL expiry; implement custom thread-safe queue.", "Hashing, Linked Lists, Concurrency", "Used doubly linked list + HashMap and discussed mutex granularity.", "Write clean modular helper methods and state time/space complexity upfront."),
                ],
            },
            {
                "role_key": "Morgan Stanley::Technology Analyst",
                "author": student_user2,
                "outcome": CandidateOutcome.OFFERED,
                "overall": "Strong emphasis on core CS fundamentals (OS, OOP, SQL) alongside medium DSA coding problems.",
                "advice": "Revise ACID properties, isolation levels, Java/C++ virtual tables, and SOLID design principles thoroughly.",
                "status": PublicationStatus.APPROVED,
                "details": [
                    (1, "Debugging 7 short C++/Java snippets; 2 coding questions (sliding window & merge intervals).", "Arrays, Debugging, OS MCQs", "Finished debugging section quickly and got 100% on both coding tasks.", "Read every debugging snippet line-by-line for off-by-one bugs."),
                    (2, "Design a parking lot system; explain deadlock prevention vs avoidance; write SQL for top-2 salaries per department.", "OOP, OS, SQL", "Used DENSE_RANK() window function and Strategy pattern for pricing.", "Keep class diagrams simple and clarify assumptions before coding."),
                ],
            },
            {
                "role_key": "Oracle::Member of Technical Staff (OCI)",
                "author": student_user,
                "outcome": CandidateOutcome.REJECTED,
                "overall": "Deep systems questioning in Round 2 covering virtual memory, page faults, and distributed locking.",
                "advice": "Don't neglect Operating Systems and Computer Networks—OCI interviewers go deep beyond DSA.",
                "status": PublicationStatus.APPROVED,
                "details": [
                    (2, "Serialize/deserialize binary tree; explain TCP 3-way handshake and TIME_WAIT state.", "Trees, Networking", "Solved tree serialization using level-order traversal; struggled slightly on TCP congestion control.", "Review Stevens/Tanenbaum TCP state transitions."),
                ],
            },
            {
                "role_key": "Amazon::Software Development Engineer Intern",
                "author": student_user2,
                "outcome": CandidateOutcome.OFFERED,
                "overall": "Two fast-paced coding rounds where every round ended with 10 minutes of Amazon Leadership Principle questions.",
                "advice": "Prepare 4-5 crisp STAR-format stories from college projects or hackathons before the interview.",
                "status": PublicationStatus.APPROVED,
                "details": [
                    (1, "Course schedule cycle detection; minimum meeting rooms required.", "Graphs, Heaps", "Topological sort with Kahn's algorithm and min-heap for end times.", "Walk through a dry run on a small example before writing final code."),
                ],
            },
            {
                "role_key": "Crest Data Systems::Software Engineer (Cloud & Security)",
                "author": student_user2,
                "outcome": CandidateOutcome.WITHDREW,
                "overall": "Practical engineering discussion focused on REST APIs, Python scripting, Docker basics, and log parsing.",
                "advice": "Know HTTP status codes, basic Linux commands, and how your college backend projects handle auth and errors.",
                "status": PublicationStatus.PENDING,  # Leaves 1 sample item in moderation queue!
                "details": [],
            },
        ]

        for exp_spec in experiences_spec:
            jr = role_lookup.get(exp_spec["role_key"])
            if not jr:
                continue
            exp, _ = InterviewExperience.objects.get_or_create(
                job_role=jr,
                author=exp_spec["author"],
                defaults={
                    "candidate_outcome": exp_spec["outcome"],
                    "overall_feedback": exp_spec["overall"],
                    "preparation_advice": exp_spec["advice"],
                    "participation_confirmed": True,
                    "status": exp_spec["status"],
                },
            )
            for rnd_num, q, topics, approach, tips in exp_spec["details"]:
                rnd = rounds_lookup.get(exp_spec["role_key"], {}).get(rnd_num)
                if rnd:
                    RoundInterviewDetail.objects.get_or_create(
                        interview_experience=exp,
                        selection_round=rnd,
                        defaults={
                            "questions_asked": q,
                            "topics_covered": topics,
                            "candidate_approach": approach,
                            "tips": tips,
                        },
                    )

        # 7. Alumni Company Reviews
        reviews_spec = [
            {
                "company": companies["Sprinklr"],
                "author": alumni_user,
                "role_family": JobRoleFamily.SOFTWARE_ENGINEER,
                "tenure": TenureBand.ONE_TO_TWO_YEARS,
                "emp_status": "CURRENT_EMPLOYEE",
                "wlb": 3,
                "culture": 4,
                "growth": 5,
                "comp": 5,
                "pros": "High engineering ownership right from month one, modern distributed Java/Kafka stack, and strong peer mentorship.",
                "cons": "Release weeks can get intense; helpful to set clear personal boundaries early.",
            },
            {
                "company": companies["Morgan Stanley"],
                "author": alumni_user,
                "role_family": JobRoleFamily.SOFTWARE_ENGINEER,
                "tenure": TenureBand.ONE_TO_TWO_YEARS,
                "emp_status": "FORMER_EMPLOYEE",
                "wlb": 4,
                "culture": 4,
                "growth": 4,
                "comp": 5,
                "pros": "Structured onboarding training, predictable work hours outside quarterly releases, and supportive engineering managers.",
                "cons": "Internal approval cycles for open-source tooling can move slowly.",
            },
            {
                "company": companies["Oracle"],
                "author": alumni_user,
                "role_family": JobRoleFamily.DATA_ENGINEER,
                "tenure": TenureBand.THREE_TO_FIVE_YEARS,
                "emp_status": "CURRENT_EMPLOYEE",
                "wlb": 5,
                "culture": 4,
                "growth": 4,
                "comp": 4,
                "pros": "Great work-life balance, deep systems exposure on cloud storage and database internals.",
                "cons": "Team mobility depends heavily on the specific OCI business unit.",
            },
            {
                "company": companies["Crest Data Systems"],
                "author": alumni_user,
                "role_family": JobRoleFamily.DEVOPS_SRE,
                "tenure": TenureBand.LESS_THAN_ONE_YEAR,
                "emp_status": "FORMER_EMPLOYEE",
                "wlb": 4,
                "culture": 5,
                "growth": 4,
                "comp": 4,
                "pros": "Friendly Gandhinagar/Ahmedabad engineering culture with hands-on exposure to Kubernetes, Splunk, and AWS.",
                "cons": "Client project rotation happens frequently.",
            },
        ]

        for rev in reviews_spec:
            CompanyReview.objects.get_or_create(
                company=rev["company"],
                author=rev["author"],
                job_role_family=rev["role_family"],
                tenure_band=rev["tenure"],
                defaults={
                    "employment_status": rev["emp_status"],
                    "work_life_rating": rev["wlb"],
                    "culture_rating": rev["culture"],
                    "growth_rating": rev["growth"],
                    "compensation_rating": rev["comp"],
                    "pros": rev["pros"],
                    "cons": rev["cons"],
                    "status": PublicationStatus.APPROVED,
                },
            )

        # 8. Preparation Resources
        resources_spec = [
            {
                "title": "Striver's SDE Sheet — 191 Curated DSA Problems",
                "resource_type": "CODING_SHEET",
                "url": "https://takeuforward.org/interviews/strivers-sde-sheet-top-coding-interview-problems/",
                "content": "Structured problem set covering arrays, trees, graphs, and dynamic programming frequently asked in Sprinklr and Amazon interviews.",
                "tags": "DSA, Sprinklr, Amazon, Graphs, DP",
            },
            {
                "title": "System Design Primer (Scalability & Caching)",
                "resource_type": "ROADMAP",
                "url": "https://github.com/donnemartin/system-design-primer",
                "content": "Step-by-step system design concepts covering load balancers, sharding, consistent hashing, and caching trade-offs.",
                "tags": "System Design, Sprinklr, Oracle, Architecture",
            },
            {
                "title": "Operating Systems & Concurrency Quick Notes",
                "resource_type": "CHEATSHEET",
                "url": "https://pages.cs.wisc.edu/~remzi/OSTEP/",
                "content": "Concise reference on virtual memory, scheduling, semaphores, and deadlocks for Oracle and Morgan Stanley rounds.",
                "tags": "OS, Concurrency, Oracle, Morgan Stanley",
            },
            {
                "title": "SQL & DBMS Normalization Practice Set",
                "resource_type": "INTERVIEW_QUESTIONS",
                "url": "https://www.interviewbit.com/sql-interview-questions/",
                "content": "Top SQL window function, indexing, ACID transaction, and B+ tree questions asked in DAU technical rounds.",
                "tags": "DBMS, SQL, Morgan Stanley, Oracle",
            },
            {
                "title": "Computer Networks TCP/IP & HTTP Guide",
                "resource_type": "CHEATSHEET",
                "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview",
                "content": "Essential HTTP, DNS, TLS handshake, and socket concepts for cloud and security interviews.",
                "tags": "Networking, Crest Data Systems, HTTP",
            },
            {
                "title": "NeetCode 150 Blind-Style Practice Roadmap",
                "resource_type": "EXTERNAL_COURSE",
                "url": "https://neetcode.io/practice",
                "content": "Pattern-grouped LeetCode roadmap ideal for 48-hour revision before online assessments.",
                "tags": "DSA, Coding Test, Amazon, TCS Digital",
            },
        ]

        for res in resources_spec:
            PreparationResource.objects.get_or_create(
                title=res["title"],
                defaults={
                    "resource_type": res["resource_type"],
                    "url": res["url"],
                    "content": res["content"],
                    "tags": res["tags"],
                    "author": student_user,
                    "status": PublicationStatus.APPROVED,
                },
            )

        # 9. Sample Pending Company Proposal & Content Report (for Moderation Queue preview)
        CompanyProposal.objects.get_or_create(
            name="Atlassian",
            defaults={
                "industry": "Developer Tools & SaaS",
                "website": "https://www.atlassian.com",
                "justification": "Expected to visit DAU for 2026-27 SDE Intern hiring.",
                "author": student_user,
                "proposal_status": "PENDING",
            },
        )
        first_exp = InterviewExperience.objects.filter(status=PublicationStatus.APPROVED).first()
        if first_exp:
            ContentReport.objects.get_or_create(
                reporter=student_user2,
                content_type="interviewexperience",
                object_id=first_exp.id,
                reason=ReportReason.INACCURATE,
                defaults={
                    "severity": ReportSeverity.LOW,
                    "details": "Round 1 duration was 90 minutes instead of 75 minutes in 2026.",
                },
            )

        # 10. Sample Personal Tasks for existing user accounts
        existing_dau_user = User.objects.filter(email="202512049@dau.ac.in").first()
        if existing_dau_user:
            tasks_spec = [
                ("Revise Graph & DP patterns for Sprinklr OA", "DSA", date.today() + timedelta(days=3), False),
                ("Practice 10 SQL window function queries for Morgan Stanley", "CORE_CS", date.today() + timedelta(days=5), False),
                ("Review OOP & SOLID design examples", "SYSTEM_DESIGN", date.today() - timedelta(days=1), True),
            ]
            for title, cat, due, done in tasks_spec:
                PreparationTask.objects.get_or_create(
                    user=existing_dau_user,
                    title=title,
                    defaults={
                        "category": cat,
                        "due_date": due,
                        "is_completed": done,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded successfully: "
                f"{Company.objects.count()} companies, "
                f"{CampusDrive.objects.count()} drives, "
                f"{JobRole.objects.count()} roles, "
                f"{SelectionRound.objects.count()} rounds, "
                f"{InterviewExperience.objects.count()} experiences, "
                f"{CompanyReview.objects.count()} reviews, "
                f"{PreparationResource.objects.count()} resources."
            )
        )
