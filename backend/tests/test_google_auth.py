import time

import pytest
import rsa
from django.test import Client
from google.auth import crypt, jwt

from apps.users.models import User
from apps.users.serializers import PublicAuthorSerializer

pytestmark = pytest.mark.django_db
ROOT = "/api/v1/auth/"


@pytest.fixture(scope="module")
def keys():
    return rsa.newkeys(1024)


@pytest.fixture
def token(keys, settings, monkeypatch):
    settings.GOOGLE_CLIENT_ID = "campus-test"
    public, private = keys
    monkeypatch.setattr("google.oauth2.id_token._fetch_certs", lambda *args: {"test": public.save_pkcs1()})
    signer = crypt.RSASigner.from_string(private.save_pkcs1(), key_id="test")

    def issue(**changes):
        now = int(time.time())
        claims = dict(sub="123456789", aud="campus-test", iss="https://accounts.google.com",
                      iat=now - 60, exp=now + 600, email="student@dau.ac.in", hd="dau.ac.in", email_verified=True)
        return jwt.encode(signer, {**claims, **changes}).decode()
    return issue


def post(client, credential, **extra):
    csrf = client.get(ROOT + "me/").json()["csrfToken"]
    return client.post(ROOT + "google/", {"credential": credential, **extra},
                       content_type="application/json", HTTP_X_CSRFTOKEN=csrf)


@pytest.mark.parametrize("changes", [{"iss": "other"}, {"aud": "other"}, {"exp": 1}, {"email_verified": False},
                                     {"hd": None}, {"hd": "other.edu"}, {"email": "x@sub.dau.ac.in"},
                                     {"email": "x@dau.ac.in.example"}, {"sub": ""}])
def test_reject_claims(client, token, changes):
    assert post(client, token(**changes)).status_code == 403
    assert not User.objects.exists()


def test_signature(client, token):
    damaged = token().rsplit(".", 1)[0] + ".YWJj"
    assert post(client, damaged).status_code == 403


def test_session_lifecycle_and_roles(token):
    client = Client(enforce_csrf_checks=True)
    credential = token()
    assert client.post(ROOT + "google/", {"credential": credential}, content_type="application/json").status_code == 403
    profile = post(client, credential, role="ADMINISTRATOR").json()["user"]
    assert profile["role"] == "VERIFIED_CONTRIBUTOR"
    assert client.get(ROOT + "me/").json()["user"] == profile
    user = User.objects.get()
    assert set(PublicAuthorSerializer(user).data) == {"username", "affiliation_label"}
    user.is_moderator = True
    user.save()
    repeat = post(client, credential).json()
    assert repeat["user"]["role"] == "MODERATOR"
    assert repeat["user"]["stablePseudonym"] == profile["stablePseudonym"]
    assert User.objects.count() == 1
    assert client.post(ROOT + "logout/").status_code == 403
    assert client.post(ROOT + "logout/", HTTP_X_CSRFTOKEN=repeat["csrfToken"]).status_code == 200
    assert client.get(ROOT + "me/").json()["user"] is None


@pytest.mark.parametrize("fields", [{"google_sub": "other"}, {"google_sub": None},
                                   {"google_sub": "123456789", "is_banned": True},
                                   {"google_sub": "123456789", "is_active": False}])
def test_denied_accounts(client, token, fields):
    User.objects.create(username="existing", email="student@dau.ac.in", **fields)
    assert post(client, token()).status_code == 403
    assert User.objects.count() == 1
