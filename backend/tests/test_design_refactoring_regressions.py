import pytest
from django.test import Client
from django.utils import timezone

from apps.common.enums import PublicationStatus
from apps.companies.models import Company
from apps.drives.models import CampusDrive, JobRole, SelectionProcess, SelectionRound
from apps.experiences.eligibility import check_recruitment_contribution_eligibility
from apps.resources.models import PreparationResource
from apps.universities.models import AcademicProgramme
from apps.users.models import User


@pytest.mark.django_db
def test_fail_closed_eligibility_when_programmes_or_intern_years_missing():
    btech = AcademicProgramme.objects.create(name="B.Tech ICT", code="BTECH_ICT", duration_years=4)
    company = Company.objects.create(name="FailClosedCorp", slug="failclosedcorp", industry="Tech")
    drive = CampusDrive.objects.create(company=company, recruitment_year=2027)
    role_no_prog = JobRole.objects.create(campus_drive=drive, title="SDE", role_type="FULL_TIME")
    role_intern_no_years = JobRole.objects.create(campus_drive=drive, title="Intern", role_type="INTERNSHIP")
    role_intern_no_years.eligible_programmes.add(btech)

    student = User.objects.create(
        email="202301777@dau.ac.in",
        google_sub="sub-fc-1",
        is_verified_contributor=True,
        academic_programme=btech,
        academic_onboarding_completed_at=timezone.now(),
    )

    ok_p, _ = check_recruitment_contribution_eligibility(student, role_no_prog, participation_confirmed=True)
    assert ok_p is False

    ok_y, _ = check_recruitment_contribution_eligibility(student, role_intern_no_years, participation_confirmed=True)
    assert ok_y is False


@pytest.mark.django_db
def test_strict_boolean_participation_confirmed_validation():
    btech = AcademicProgramme.objects.create(name="B.Tech ICT", code="BTECH_ICT", duration_years=4)
    company = Company.objects.create(name="StrictBoolCorp", slug="strictboolcorp", industry="Tech")
    drive = CampusDrive.objects.create(company=company, recruitment_year=2027)
    role = JobRole.objects.create(campus_drive=drive, title="SDE", role_type="FULL_TIME")
    role.eligible_programmes.add(btech)

    student = User.objects.create(
        email="202301778@dau.ac.in",
        google_sub="sub-sb-1",
        is_verified_contributor=True,
        academic_programme=btech,
        academic_onboarding_completed_at=timezone.now(),
    )
    client = Client()
    client.force_login(student)

    for bad_val in ['"false"', '"true"', '1', '[]']:
        res = client.post(
            "/api/v1/experiences/",
            data=f'{{"jobRoleId":{role.id},"participationConfirmed":{bad_val},"overallFeedback":"Test"}}',
            content_type="application/json",
        )
        assert res.status_code == 400


@pytest.mark.django_db
def test_resource_creation_and_retrieval_field_mapping():
    user = User.objects.create(
        email="202301779@dau.ac.in",
        google_sub="sub-res-1",
        is_verified_contributor=True,
    )
    client = Client()
    client.force_login(user)

    res_bad = client.post(
        "/api/v1/resources/",
        data='{"title":"DSA Sheet","url":"not-a-url","topic":"DSA"}',
        content_type="application/json",
    )
    assert res_bad.status_code == 400

    res_ok = client.post(
        "/api/v1/resources/",
        data='{"title":"Striver SDE Sheet","url":"https://takeuforward.org","topic":"DSA","description":"Top problems","tags":"dsa,arrays"}',
        content_type="application/json",
    )
    assert res_ok.status_code == 201
    rid = res_ok.json()["id"]
    PreparationResource.objects.filter(pk=rid).update(status=PublicationStatus.APPROVED)

    res_get = client.get("/api/v1/resources/")
    assert res_get.status_code == 200
    assert any(r["title"] == "Striver SDE Sheet" and r["description"] == "Top problems" for r in res_get.json()["resources"])


@pytest.mark.django_db
def test_drive_publication_rejects_unconfigured_eligibility():
    admin = User(username="pub_admin", is_administrator=True, is_active=True)
    admin.set_password("StrongPass123!")
    super(User, admin).save()

    company = Company.objects.create(name="PubCorp", slug="pubcorp", industry="Tech")
    drive = CampusDrive.objects.create(company=company, recruitment_year=2027)
    role = JobRole.objects.create(campus_drive=drive, title="SDE", role_type="FULL_TIME")
    sp = SelectionProcess.objects.create(job_role=role)
    SelectionRound.objects.create(selection_process=sp, round_number=1, name="OA", round_type="ONLINE_ASSESSMENT")

    client = Client()
    client.force_login(admin)
    res = client.patch(f"/api/v1/admin/drives/{drive.id}/", data='{"status":"APPROVED"}', content_type="application/json")
    assert res.status_code == 400
