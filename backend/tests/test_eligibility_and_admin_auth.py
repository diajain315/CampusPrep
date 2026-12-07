import pytest
from django.db import IntegrityError
from django.test import Client
from django.utils import timezone

from apps.companies.models import Company
from apps.drives.models import CampusDrive, JobRole, RecruitmentCycle, SelectionProcess
from apps.experiences.eligibility import check_recruitment_contribution_eligibility
from apps.universities.models import AcademicProgramme
from apps.users.models import User


@pytest.mark.django_db
def test_programme_duration_and_graduation_year_calculation():
    btech = AcademicProgramme.objects.create(name="B.Tech ICT", code="BTECH_ICT", duration_years=4)
    msc = AcademicProgramme.objects.create(name="M.Sc. DS", code="MSC_DS", duration_years=2)

    u1 = User.objects.create(email="202301001@dau.ac.in", google_sub="s1", academic_programme=btech)
    u2 = User.objects.create(email="202501001@dau.ac.in", google_sub="s2", academic_programme=msc)

    assert u1.joining_batch == 2023
    assert u1.expected_graduation_year == 2027
    assert u2.joining_batch == 2025
    assert u2.expected_graduation_year == 2027


@pytest.mark.django_db
def test_only_one_current_recruitment_cycle_allowed():
    RecruitmentCycle.objects.create(start_year=2025, end_year=2026, label="2025-26", is_current=True)
    with pytest.raises(IntegrityError):
        RecruitmentCycle.objects.create(start_year=2026, end_year=2027, label="2026-27", is_current=True)


@pytest.mark.django_db
def test_recruitment_contribution_eligibility_rules():
    btech = AcademicProgramme.objects.create(name="B.Tech ICT", code="BTECH_ICT", duration_years=4)
    msc = AcademicProgramme.objects.create(name="M.Sc. DS", code="MSC_DS", duration_years=2)
    company = Company.objects.create(name="Sprinklr", slug="sprinklr", industry="SaaS", overview="CXM")

    drive_2027 = CampusDrive.objects.create(company=company, recruitment_year=2027, drive_title="FT")
    role_ft = JobRole.objects.create(campus_drive=drive_2027, title="SDE", role_type="FULL_TIME")
    role_ft.eligible_programmes.add(btech)

    drive_intern = CampusDrive.objects.create(company=company, recruitment_year=2026, drive_title="Intern")
    role_intern = JobRole.objects.create(
        campus_drive=drive_intern,
        title="SDE Intern",
        role_type="INTERNSHIP",
        eligible_graduation_years=[2027],
    )
    role_intern.eligible_programmes.add(btech)

    student_btech_2027 = User.objects.create(
        email="202301010@dau.ac.in",
        google_sub="s-elig-1",
        is_verified_contributor=True,
        academic_programme=btech,
        academic_onboarding_completed_at=timezone.now(),
    )
    student_msc_2027 = User.objects.create(
        email="202501010@dau.ac.in",
        google_sub="s-elig-2",
        is_verified_contributor=True,
        academic_programme=msc,
        academic_onboarding_completed_at=timezone.now(),
    )

    ok, _ = check_recruitment_contribution_eligibility(student_btech_2027, role_ft, participation_confirmed=True)
    assert ok is True

    ok_msc, reason_msc = check_recruitment_contribution_eligibility(student_msc_2027, role_ft, participation_confirmed=True)
    assert ok_msc is False
    assert "programme" in reason_msc.lower()

    ok_intern, _ = check_recruitment_contribution_eligibility(student_btech_2027, role_intern, participation_confirmed=True)
    assert ok_intern is True

    # Direct API bypass attempt without participation_confirmed
    SelectionProcess.objects.create(job_role=role_ft)
    client = Client()
    client.force_login(student_btech_2027)
    res = client.post(
        "/api/v1/experiences/",
        data=f'{{"jobRoleId": {role_ft.id}, "participationConfirmed": false, "overallFeedback": "Test"}}',
        content_type="application/json",
    )
    assert res.status_code == 403


@pytest.mark.django_db
def test_admin_username_password_auth_and_student_rejection():
    admin_user = User(username="pc_admin", is_administrator=True, is_active=True)
    admin_user.set_password("StrongPass123!")
    super(User, admin_user).save()

    student = User(username="student_user", email="202301099@dau.ac.in", is_active=True)
    student.set_password("StrongPass123!")
    super(User, student).save()

    client = Client()
    res_stu = client.post(
        "/api/v1/admin/auth/login/",
        data='{"username":"student_user","password":"StrongPass123!"}',
        content_type="application/json",
    )
    assert res_stu.status_code == 403

    res_adm = client.post(
        "/api/v1/admin/auth/login/",
        data='{"username":"pc_admin","password":"StrongPass123!"}',
        content_type="application/json",
    )
    assert res_adm.status_code == 200
    assert res_adm.json()["admin"]["username"] == "pc_admin"
    assert client.get("/api/v1/admin/overview/").status_code == 200
