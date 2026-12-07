import pytest
from django.test import Client

from apps.drives.models import CampusDrive
from apps.users.models import AdminAuditLog, User


@pytest.mark.django_db
def test_admin_company_crud_validation_and_safe_delete():
    admin = User(username="comp_admin", is_administrator=True, is_active=True)
    admin.set_password("StrongPass123!")
    super(User, admin).save()

    client = Client()
    client.force_login(admin)

    # Create company with website & logoUrl
    res_create = client.post(
        "/api/v1/admin/companies/",
        data='{"name":"Sprinklr","industry":"Enterprise SaaS","website":"https://www.sprinklr.com","headquarters":"New York","overview":"CXM platform","isVerified":true}',
        content_type="application/json",
    )
    assert res_create.status_code == 201
    comp = res_create.json()["company"]
    assert comp["slug"] == "sprinklr"
    assert comp["website"] == "https://www.sprinklr.com"
    assert AdminAuditLog.objects.filter(action="CREATE_COMPANY", target_id=comp["id"]).exists()

    # Duplicate name rejected with field-level error
    res_dup = client.post(
        "/api/v1/admin/companies/",
        data='{"name":"sprinklr","industry":"SaaS"}',
        content_type="application/json",
    )
    assert res_dup.status_code == 400
    assert "name" in res_dup.json()["errors"]

    # Invalid URL rejected
    res_bad_url = client.post(
        "/api/v1/admin/companies/",
        data='{"name":"Oracle","industry":"Database","website":"not-a-url"}',
        content_type="application/json",
    )
    assert res_bad_url.status_code == 400
    assert "website" in res_bad_url.json()["errors"]

    # Update company
    res_patch = client.patch(
        f"/api/v1/admin/companies/{comp['id']}/",
        data='{"name":"Sprinklr Inc.","industry":"Enterprise SaaS","headquarters":"NYC"}',
        content_type="application/json",
    )
    assert res_patch.status_code == 200
    assert res_patch.json()["company"]["name"] == "Sprinklr Inc."

    # Safe delete blocked when CampusDrive exists
    CampusDrive.objects.create(company_id=comp["id"], recruitment_year=2026)
    res_del_blocked = client.delete(f"/api/v1/admin/companies/{comp['id']}/")
    assert res_del_blocked.status_code == 409

    # Safe delete succeeds when no drives exist
    CampusDrive.objects.filter(company_id=comp["id"]).delete()
    res_del_ok = client.delete(f"/api/v1/admin/companies/{comp['id']}/")
    assert res_del_ok.status_code == 200
    assert AdminAuditLog.objects.filter(action="DELETE_COMPANY", target_id=comp["id"]).exists()
