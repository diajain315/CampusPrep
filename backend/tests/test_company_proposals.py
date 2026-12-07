import json
import pytest
from django.test import Client

from apps.common.enums import ProposalStatus
from apps.companies.models import Company, CompanyProposal
from apps.users.models import User


def _create_user(username, *, is_verified=False, is_admin=False):
    user = User(
        username=username,
        is_verified_contributor=is_verified,
        is_administrator=is_admin,
        is_active=True,
    )
    user.set_password("StrongPass123!")
    super(User, user).save()
    return user


@pytest.mark.django_db
def test_anonymous_visitor_cannot_propose_company():
    # Arrange
    client = Client()
    payload = json.dumps({"name": "Stripe", "industry": "FinTech"})

    # Act
    response = client.post("/api/v1/companies/proposals/", data=payload, content_type="application/json")

    # Assert
    assert response.status_code == 401
    assert not CompanyProposal.objects.filter(name="Stripe").exists()


@pytest.mark.django_db
def test_unverified_user_cannot_propose_company():
    # Arrange
    unverified_user = _create_user("unverified_visitor", is_verified=False)
    client = Client()
    client.force_login(unverified_user)
    payload = json.dumps({"name": "Stripe", "industry": "FinTech"})

    # Act
    response = client.post("/api/v1/companies/proposals/", data=payload, content_type="application/json")

    # Assert
    assert response.status_code == 403
    assert not CompanyProposal.objects.filter(name="Stripe").exists()


@pytest.mark.django_db
def test_admin_session_gets_clear_guidance_if_not_verified_contributor():
    admin_only = _create_user("admin_no_dau", is_verified=False, is_admin=True)
    client = Client()
    client.force_login(admin_only)
    payload = json.dumps({"name": "Stripe", "industry": "FinTech"})

    response = client.post("/api/v1/companies/proposals/", data=payload, content_type="application/json")

    assert response.status_code == 403
    assert "signed in as admin" in response.json()["error"].lower()


@pytest.mark.django_db
def test_verified_contributor_proposal_and_admin_approval_workflow():
    # Arrange
    contributor = _create_user("dau_verified_student", is_verified=True)
    admin_user = _create_user("comp_proposal_admin", is_verified=True, is_admin=True)
    client = Client()
    client.force_login(contributor)

    payload = json.dumps({
        "name": "Databricks",
        "industry": "Data & AI",
        "website": "https://www.databricks.com",
        "justification": "Upcoming campus recruitment drive.",
    })

    # Act: submit proposal as verified contributor
    create_res = client.post("/api/v1/companies/proposals/", data=payload, content_type="application/json")

    # Assert: created as PENDING
    assert create_res.status_code == 201
    data = create_res.json()
    assert data["proposalStatus"] == ProposalStatus.PENDING
    proposal = CompanyProposal.objects.get(pk=data["id"])
    assert proposal.author_id == contributor.id
    assert not Company.objects.filter(name__iexact="Databricks").exists()

    # Act: duplicate pending proposal rejected
    dup_res = client.post("/api/v1/companies/proposals/", data=payload, content_type="application/json")
    assert dup_res.status_code == 400

    # Act: admin approves the proposal
    client.force_login(admin_user)
    approve_res = client.post(
        f"/api/v1/admin/moderation/proposal/{proposal.id}/",
        data=json.dumps({"decision": "APPROVED"}),
        content_type="application/json",
    )

    # Assert: proposal approved and Company created
    assert approve_res.status_code == 200
    proposal.refresh_from_db()
    assert proposal.proposal_status == ProposalStatus.APPROVED
    company = Company.objects.get(name="Databricks")
    assert company.slug == "databricks"
    assert company.industry == "Data & AI"
    assert company.website == "https://www.databricks.com"
    assert company.is_verified is True

    # Act: proposing an already listed company returns 400
    client.force_login(contributor)
    existing_res = client.post("/api/v1/companies/proposals/", data=payload, content_type="application/json")
    assert existing_res.status_code == 400
