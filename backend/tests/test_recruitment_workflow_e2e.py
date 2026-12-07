import pytest
from django.test import Client
from django.utils import timezone

from apps.drives.models import RecruitmentCycle
from apps.universities.models import AcademicProgramme
from apps.users.models import User


@pytest.mark.django_db
def test_complete_recruitment_workflow_end_to_end():
    admin = User(username="e2e_admin", is_administrator=True, is_active=True)
    admin.set_password("StrongPass123!")
    super(User, admin).save()

    btech = AcademicProgramme.objects.create(name="B.Tech ICT", code="BTECH_ICT", duration_years=4)
    msc = AcademicProgramme.objects.create(name="M.Sc. DS", code="MSC_DS", duration_years=2)
    cycle = RecruitmentCycle.objects.create(start_year=2026, end_year=2027, label="2026-27", is_current=True)

    c_admin = Client()
    c_admin.force_login(admin)

    # 1. Create Company
    res_comp = c_admin.post(
        "/api/v1/admin/companies/",
        data='{"name":"Atlassian","industry":"SaaS"}',
        content_type="application/json",
    )
    assert res_comp.status_code == 201
    comp_id = res_comp.json()["company"]["id"]

    # 2. Verify in admin company listing (dropdown source)
    res_list = c_admin.get("/api/v1/admin/companies/?pageSize=50")
    assert any(c["id"] == comp_id for c in res_list.json()["companies"])

    # 3. Create Campus Drive
    res_drv = c_admin.post(
        "/api/v1/admin/drives/",
        data=f'{{"companyId":"{comp_id}","recruitmentCycleId":{cycle.id}}}',
        content_type="application/json",
    )
    assert res_drv.status_code == 201
    drive_id = res_drv.json()["id"]

    # 4. Add Full-Time role (B.Tech only) & Internship role (M.Sc. 2027)
    r1 = c_admin.post(
        f"/api/v1/admin/drives/{drive_id}/roles/",
        data=f'{{"title":"SDE-1","roleType":"FULL_TIME","totalCtc":"3200000","eligibleProgrammeIds":[{btech.id}]}}',
        content_type="application/json",
    )
    assert r1.status_code == 201
    role_ft_id = r1.json()["id"]

    r2 = c_admin.post(
        f"/api/v1/admin/drives/{drive_id}/roles/",
        data=f'{{"title":"Data Intern","roleType":"INTERNSHIP","monthlyStipend":"50000","eligibleProgrammeIds":[{msc.id}],"eligibleGraduationYears":[2027]}}',
        content_type="application/json",
    )
    assert r2.status_code == 201
    role_intern_id = r2.json()["id"]
    assert c_admin.post(f"/api/v1/admin/roles/{role_intern_id}/rounds/", data='{"name":"Resume & OA","roundType":"ONLINE_ASSESSMENT"}', content_type="application/json").status_code == 201

    # 5. Add & reorder Selection Rounds on role_ft_id
    rnd1 = c_admin.post(f"/api/v1/admin/roles/{role_ft_id}/rounds/", data='{"name":"OA","roundType":"ONLINE_ASSESSMENT"}', content_type="application/json")
    rnd2 = c_admin.post(f"/api/v1/admin/roles/{role_ft_id}/rounds/", data='{"name":"Tech 1","roundType":"TECHNICAL_INTERVIEW"}', content_type="application/json")
    assert rnd1.status_code == 201 and rnd2.status_code == 201
    assert c_admin.patch(f"/api/v1/admin/rounds/{rnd2.json()['id']}/", data='{"direction":"UP"}', content_type="application/json").status_code == 200

    # 6. Publish Drive
    res_pub = c_admin.patch(f"/api/v1/admin/drives/{drive_id}/", data='{"status":"APPROVED"}', content_type="application/json")
    assert res_pub.status_code == 200

    # 7. Public API reflects published drive
    pub = Client().get("/api/v1/companies/atlassian/")
    assert pub.status_code == 200
    assert len(pub.json()["drives"]) == 1

    # 8. Eligible B.Tech 2027 student can contribute; M.Sc. 2027 cannot contribute to B.Tech role
    stu_btech = User.objects.create(email="202301888@dau.ac.in", google_sub="btech-888", is_verified_contributor=True, academic_programme=btech, academic_onboarding_completed_at=timezone.now())
    stu_msc = User.objects.create(email="202501888@dau.ac.in", google_sub="msc-888", is_verified_contributor=True, academic_programme=msc, academic_onboarding_completed_at=timezone.now())

    c_b = Client()
    c_b.force_login(stu_btech)
    assert c_b.post("/api/v1/experiences/", data=f'{{"jobRoleId":{role_ft_id},"participationConfirmed":true,"overallFeedback":"Great"}}', content_type="application/json").status_code == 201

    c_m = Client()
    c_m.force_login(stu_msc)
    assert c_m.post("/api/v1/experiences/", data=f'{{"jobRoleId":{role_ft_id},"participationConfirmed":true,"overallFeedback":"Blocked"}}', content_type="application/json").status_code == 403
