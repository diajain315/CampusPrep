import pytest
from django.test import Client

from apps.universities.models import AcademicProgramme
from apps.users.models import AdminAuditLog, User


@pytest.mark.django_db
def test_admin_users_directory_search_pagination_and_no_secret_leakage():
    admin = User(username="pc_admin_1", is_administrator=True, is_active=True)
    admin.set_password("StrongPass123!")
    super(User, admin).save()

    btech = AcademicProgramme.objects.create(name="B.Tech ICT", code="BTECH_ICT", duration_years=4)
    student = User.objects.create(
        email="202301555@dau.ac.in",
        google_sub="secret-google-sub",
        first_name="Aarav",
        last_name="Shah",
        academic_programme=btech,
        is_verified_contributor=True,
    )

    client = Client()
    client.force_login(admin)

    res = client.get("/api/v1/admin/users/?q=202301555&programme=BTECH_ICT")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 1
    row = data["users"][0]
    assert row["studentId"] == "202301555"
    assert row["expectedGraduationYear"] == 2027
    assert "password" not in row
    assert "google_sub" not in row

    detail = client.get(f"/api/v1/admin/users/{student.pk}/")
    assert detail.status_code == 200
    assert "contributions" in detail.json()["user"]


@pytest.mark.django_db
def test_self_ban_and_superadmin_protection_and_academic_audit():
    pc_admin = User(username="pc_admin_2", is_administrator=True, is_active=True)
    pc_admin.set_password("StrongPass123!")
    super(User, pc_admin).save()

    super_admin = User(username="super_admin_2", is_administrator=True, is_superuser=True, is_active=True)
    super_admin.set_password("StrongPass123!")
    super(User, super_admin).save()

    student = User.objects.create(email="202301666@dau.ac.in", google_sub="sub-666")
    prog = AcademicProgramme.objects.create(name="M.Sc. DS", code="MSC_DS", duration_years=2)

    client = Client()
    client.force_login(pc_admin)

    # Self-ban blocked
    assert client.post(f"/api/v1/admin/users/{pc_admin.pk}/ban/", data='{"reason":"test"}', content_type="application/json").status_code == 403

    # Modifying Super Admin blocked for Placement Cell Admin
    assert client.post(f"/api/v1/admin/users/{super_admin.pk}/ban/", data='{"reason":"test"}', content_type="application/json").status_code == 403

    # Academic correction requires reason and writes AdminAuditLog
    res_no_reason = client.patch(
        f"/api/v1/admin/users/{student.pk}/academic/",
        data=f'{{"programmeId":{prog.id},"graduationYearOverride":2028}}',
        content_type="application/json",
    )
    assert res_no_reason.status_code == 400

    res_ok = client.patch(
        f"/api/v1/admin/users/{student.pk}/academic/",
        data=f'{{"programmeId":{prog.id},"graduationYearOverride":2028,"reason":"Approved extension"}}',
        content_type="application/json",
    )
    assert res_ok.status_code == 200
    student.refresh_from_db()
    assert student.expected_graduation_year == 2028
    assert AdminAuditLog.objects.filter(action="ADMIN_ACADEMIC_CORRECTION", target_id=str(student.pk)).exists()
