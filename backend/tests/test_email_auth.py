import json
import pytest
from django.test import Client

from apps.users.models import User


@pytest.mark.django_db
def test_dau_email_registration_and_login_flow():
    # Arrange
    client = Client(enforce_csrf_checks=True)
    csrf_token = client.get("/api/v1/auth/me/").json()["csrfToken"]

    # Non-DAU domain rejected
    res_external = client.post(
        "/api/v1/auth/register/",
        data=json.dumps({"email": "user@gmail.com", "password": "Password123!"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    assert res_external.status_code == 403

    # Unregistered DAU email trying to sign in gets 'register first' guidance
    unregistered_login = client.post(
        "/api/v1/auth/login/",
        data=json.dumps({"email": "202309999@dau.ac.in", "password": "Password123!"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    assert unregistered_login.status_code == 404
    assert "register first" in unregistered_login.json()["error"].lower()

    # Short password rejected
    res_short = client.post(
        "/api/v1/auth/register/",
        data=json.dumps({"email": "202301111@dau.ac.in", "password": "short"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    assert res_short.status_code == 400

    # Valid DAU registration succeeds (201) without logging in yet
    res_reg = client.post(
        "/api/v1/auth/register/",
        data=json.dumps({
            "email": "202301111@dau.ac.in",
            "password": "StrongPassword123!",
            "firstName": "Diya",
            "lastName": "Patel",
        }),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    assert res_reg.status_code == 201
    reg_data = res_reg.json()
    assert reg_data["user"] is None
    assert User.objects.filter(email="202301111@dau.ac.in", student_id="202301111", is_verified_contributor=True).exists()
    assert client.get("/api/v1/auth/me/").json()["user"] is None

    # Duplicate email registration rejected
    res_dup = client.post(
        "/api/v1/auth/register/",
        data=json.dumps({"email": "202301111@dau.ac.in", "password": "StrongPassword123!"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=reg_data["csrfToken"],
    )
    assert res_dup.status_code == 409

    next_csrf = res_dup.json().get("csrfToken") or reg_data["csrfToken"]

    bad_login = client.post(
        "/api/v1/auth/login/",
        data=json.dumps({"email": "202301111@dau.ac.in", "password": "WrongPassword!"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=next_csrf,
    )
    assert bad_login.status_code == 401
    assert "invalid" in bad_login.json()["error"].lower()

    ok_login = client.post(
        "/api/v1/auth/login/",
        data=json.dumps({"email": "202301111@dau.ac.in", "password": "StrongPassword123!"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=next_csrf,
    )
    assert ok_login.status_code == 200
    assert ok_login.json()["user"]["email"] == "202301111@dau.ac.in"

    # Banned account denied
    user = User.objects.get(email="202301111@dau.ac.in")
    user.is_banned = True
    user.save(update_fields=["is_banned"])
    banned_login = client.post(
        "/api/v1/auth/login/",
        data=json.dumps({"email": "202301111@dau.ac.in", "password": "StrongPassword123!"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=ok_login.json()["csrfToken"],
    )
    assert banned_login.status_code == 403


@pytest.mark.django_db
def test_password_registered_user_can_also_sign_in_with_google(monkeypatch):
    # Arrange: user registers with email + password
    client = Client(enforce_csrf_checks=True)
    csrf_token = client.get("/api/v1/auth/me/").json()["csrfToken"]
    res_reg = client.post(
        "/api/v1/auth/register/",
        data=json.dumps({"email": "202512014@dau.ac.in", "password": "StrongPassword123!"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=csrf_token,
    )
    assert res_reg.status_code == 201
    next_csrf = res_reg.json()["csrfToken"]

    # Mock Google token verification for the same @dau.ac.in user
    monkeypatch.setattr("django.conf.settings.GOOGLE_CLIENT_ID", "client-id")
    monkeypatch.setattr(
        "apps.users.google_auth.verify_oauth2_token",
        lambda credential, req, aud: {
            "sub": "google-sub-202512014",
            "email": "202512014@dau.ac.in",
            "hd": "dau.ac.in",
            "email_verified": True,
        },
    )

    # Act: sign in with Google on the same account
    google_res = client.post(
        "/api/v1/auth/google/",
        data=json.dumps({"credential": "fake-google-token"}),
        content_type="application/json",
        HTTP_X_CSRFTOKEN=next_csrf,
    )

    # Assert: Google login succeeds, links google_sub, and password login still works
    assert google_res.status_code == 200
    assert google_res.json()["user"]["email"] == "202512014@dau.ac.in"
    user = User.objects.get(email="202512014@dau.ac.in")
    assert user.google_sub == "google-sub-202512014"
    assert user.check_password("StrongPassword123!") is True

