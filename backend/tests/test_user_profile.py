import logging
from unittest.mock import patch

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client

from apps.companies.models import Company
from apps.drives.models import CampusDrive, JobRole, SelectionProcess
from apps.experiences.models import InterviewExperience
from apps.users.google_auth import authenticate_google
from apps.users.models import User
from apps.users.services import (
    admin_correct_user_name,
    set_identity_visibility,
    update_user_name_once,
)


@pytest.mark.django_db
def test_student_id_and_batch_year_derived_from_numeric_dau_email():
    user = User.objects.create(email="202201100@dau.ac.in", google_sub="sub-stu-1")
    assert user.student_id == "202201100"
    assert user.batch_year == 2022


@pytest.mark.django_db
def test_non_student_dau_email_has_no_student_id_or_batch_year():
    user = User.objects.create(email="faculty.lead@dau.ac.in", google_sub="sub-fac-1")
    assert user.student_id is None
    assert user.batch_year is None


@pytest.mark.django_db
def test_one_time_name_update_and_lockout():
    user = User.objects.create(
        email="202201101@dau.ac.in",
        google_sub="sub-one-1",
        first_name="Old",
        last_name="Name",
        is_verified_contributor=True,
    )
    updated = update_user_name_once(user, "Aman", "Patel")
    assert updated.first_name == "Aman"
    assert updated.last_name == "Patel"
    assert updated.name_updated_at is not None

    with pytest.raises(PermissionDenied):
        update_user_name_once(updated, "Another", "Name")


@pytest.mark.django_db
def test_concurrent_name_update_cannot_bypass_one_time_limit():
    user = User.objects.create(
        email="202201102@dau.ac.in",
        google_sub="sub-conc-1",
        first_name="Initial",
        last_name="User",
    )
    stale_copy = User.objects.get(pk=user.pk)

    update_user_name_once(user, "First", "Update")
    with pytest.raises(PermissionDenied):
        update_user_name_once(stale_copy, "Second", "Update")


@pytest.mark.django_db
def test_subsequent_google_login_never_overwrites_corrected_name():
    claims_first = {
        "hd": "dau.ac.in",
        "email_verified": True,
        "email": "202201103@dau.ac.in",
        "sub": "sub-goog-1",
        "given_name": "GoogleFirst",
        "family_name": "GoogleLast",
    }
    with patch("apps.users.google_auth.verify_oauth2_token", return_value=claims_first), patch(
        "django.conf.settings.GOOGLE_CLIENT_ID", "test-client-id"
    ):
        user = authenticate_google("fake-token")
        assert user.first_name == "GoogleFirst"
        assert user.last_name == "GoogleLast"

        update_user_name_once(user, "Corrected", "Student")

        user_again = authenticate_google("fake-token")
        assert user_again.first_name == "Corrected"
        assert user_again.last_name == "Student"


@pytest.mark.django_db
def test_admin_name_correction_and_audit_logging(caplog):
    admin = User.objects.create(
        email="admin.spc@dau.ac.in",
        google_sub="sub-adm-1",
        is_administrator=True,
    )
    student = User.objects.create(
        email="202201104@dau.ac.in",
        google_sub="sub-stu-4",
        first_name="Wrong",
        last_name="Name",
    )
    with caplog.at_level(logging.INFO, logger="apps.users.audit"):
        corrected = admin_correct_user_name(admin, student, "Right", "Name", reason="Typo fix")

    assert corrected.first_name == "Right"
    assert corrected.last_name == "Name"
    assert "admin_name_correction" in caplog.text

    non_admin = User.objects.create(email="202201105@dau.ac.in", google_sub="sub-non-1")
    with pytest.raises(PermissionDenied):
        admin_correct_user_name(non_admin, student, "Hack", "Name")


@pytest.mark.django_db
def test_profile_endpoint_privacy_and_one_time_patch():
    client = Client()
    assert client.get("/api/v1/auth/profile/").status_code == 401
    assert client.patch("/api/v1/auth/profile/", data="{}", content_type="application/json").status_code == 401

    user = User.objects.create(
        email="202201106@dau.ac.in",
        google_sub="sub-api-1",
        first_name="Init",
        last_name="User",
        is_verified_contributor=True,
    )
    client.force_login(user)

    res_get = client.get("/api/v1/auth/profile/")
    assert res_get.status_code == 200
    data = res_get.json()["user"]
    assert data["studentId"] == "202201106"
    assert data["batchYear"] == 2022
    assert data["canEditName"] is True

    res_patch = client.patch(
        "/api/v1/auth/profile/",
        data='{"firstName":"Verified","lastName":"Student","studentId":"999999999"}',
        content_type="application/json",
    )
    assert res_patch.status_code == 200
    patched = res_patch.json()["user"]
    assert patched["fullName"] == "Verified Student"
    assert patched["studentId"] == "202201106"
    assert patched["canEditName"] is False

    res_second = client.patch(
        "/api/v1/auth/profile/",
        data='{"firstName":"Again","lastName":"Blocked"}',
        content_type="application/json",
    )
    assert res_second.status_code == 403


@pytest.mark.django_db
def test_reveal_identity_requires_confirmed_name():
    user = User.objects.create(
        email="202201107@dau.ac.in",
        google_sub="sub-rev-1",
        first_name="",
        last_name="",
        is_verified_contributor=True,
    )
    company = Company.objects.create(name="TestCorp", slug="testcorp", industry="Software", overview="Test")
    drive = CampusDrive.objects.create(company=company, recruitment_year=2026, eligibility_summary="All")
    role = JobRole.objects.create(campus_drive=drive, title="SDE", role_type="FULL_TIME")
    SelectionProcess.objects.create(job_role=role)
    exp = InterviewExperience.objects.create(
        job_role=role,
        author=user,
        candidate_outcome="OFFERED",
    )

    with pytest.raises(ValidationError):
        set_identity_visibility(exp, user, reveal=True, consent=True)
