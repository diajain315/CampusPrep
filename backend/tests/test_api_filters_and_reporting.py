import json
import pytest
from django.test import Client

from apps.common.enums import CandidateOutcome, PublicationStatus
from apps.companies.models import Company
from apps.drives.models import CampusDrive, JobRole, SelectionProcess, SelectionRound
from apps.experiences.models import InterviewExperience, RoundInterviewDetail
from apps.moderation.models import ContentReport
from apps.users.models import User


@pytest.mark.django_db
def test_experience_filters_and_frontend_report_payload_compatibility():
    # Arrange
    author = User.objects.create(email="202301701@dau.ac.in", is_verified_contributor=True)
    reporter = User.objects.create(email="202301702@dau.ac.in", is_verified_contributor=True)
    comp = Company.objects.create(name="Sprinklr", slug="sprinklr", industry="Enterprise SaaS")
    drive_2025 = CampusDrive.objects.create(company=comp, recruitment_year=2025, status=PublicationStatus.APPROVED)
    drive_2026 = CampusDrive.objects.create(company=comp, recruitment_year=2026, status=PublicationStatus.APPROVED)
    role_2025 = JobRole.objects.create(campus_drive=drive_2025, title="Product Engineer", role_type="FULL_TIME")
    role_2026 = JobRole.objects.create(campus_drive=drive_2026, title="SDE Intern", role_type="INTERNSHIP")
    proc_2026 = SelectionProcess.objects.create(job_role=role_2026)
    rnd = SelectionRound.objects.create(selection_process=proc_2026, round_number=1, round_type="TECHNICAL_INTERVIEW", name="Tech 1")

    exp_2025 = InterviewExperience.objects.create(
        job_role=role_2025,
        author=author,
        candidate_outcome=CandidateOutcome.REJECTED,
        overall_feedback="Focused on DBMS locking.",
        status=PublicationStatus.APPROVED,
    )
    exp_2026 = InterviewExperience.objects.create(
        job_role=role_2026,
        author=author,
        candidate_outcome=CandidateOutcome.OFFERED,
        overall_feedback="Smooth technical interviews.",
        status=PublicationStatus.APPROVED,
    )
    RoundInterviewDetail.objects.create(
        interview_experience=exp_2026,
        selection_round=rnd,
        questions_asked="Implement Dijkstra shortest path.",
        topics_covered="Graphs, Dijkstra",
    )

    client = Client()

    # Act & Assert: Filter by candidateOutcome
    res_outcome = client.get("/api/v1/experiences/?candidateOutcome=OFFERED").json()["experiences"]
    assert [e["id"] for e in res_outcome] == [str(exp_2026.id)]

    # Act & Assert: Filter by recruitmentYear
    res_year = client.get("/api/v1/experiences/?recruitmentYear=2025").json()["experiences"]
    assert [e["id"] for e in res_year] == [str(exp_2025.id)]

    # Act & Assert: Search across round questions & topics
    res_search = client.get("/api/v1/experiences/?searchQuery=Dijkstra").json()["experiences"]
    assert [e["id"] for e in res_search] == [str(exp_2026.id)]

    # Act & Assert: Submit report using ReportContentModal payload shape
    client.force_login(reporter)
    res_report = client.post(
        "/api/v1/moderation/reports/",
        data=json.dumps({
            "targetContentType": "INTERVIEW_EXPERIENCE",
            "targetObjectId": str(exp_2025.id),
            "reason": "INACCURATE_INFORMATION",
            "severity": "ORDINARY",
            "details": "Year detail typo.",
        }),
        content_type="application/json",
    )
    assert res_report.status_code == 201, res_report.content
    report = ContentReport.objects.get(pk=res_report.json()["id"])
    assert report.content_type == "interviewexperience"
    assert report.reason == "INACCURATE"
    assert report.severity == "MEDIUM"
