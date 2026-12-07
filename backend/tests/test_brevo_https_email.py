import io
import json
import urllib.error
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.core.mail import EmailMultiAlternatives, send_mail
from django.core.management import call_command
from django.test import Client, override_settings
from django.utils import timezone

from apps.common.email_backend import BREVO_TRANSACTIONAL_URL, BrevoEmailError
from apps.users.models import User
from apps.workspace.models import PreparationTask


class _FakeResponse:
    def __init__(self, status=201, payload=None):
        self.status = status
        self._body = json.dumps(payload or {"messageId": "<msg-123@brevo>"}).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@override_settings(
    EMAIL_BACKEND="apps.common.email_backend.BrevoHTTPSEmailBackend",
    BREVO_API_KEY="xkeysib-test-key",
    BREVO_SENDER_EMAIL="noreply@dau.ac.in",
    BREVO_SENDER_NAME="CampusPrep",
    EMAIL_DELIVERY_ENABLED=True,
    EMAIL_STAGING_MODE=False,
)
def test_brevo_https_success_and_html_payload():
    captured = {}

    def fake_urlopen(req, timeout=None):
        captured["url"] = req.full_url
        captured["headers"] = dict(req.header_items())
        captured["body"] = json.loads(req.data.decode("utf-8"))
        captured["timeout"] = timeout
        return _FakeResponse(201, {"messageId": "<ok-1>"})

    msg = EmailMultiAlternatives(
        subject="Test Subject",
        body="Plain body",
        from_email="CampusPrep <noreply@dau.ac.in>",
        to=["student@dau.ac.in"],
        reply_to=["support@dau.ac.in"],
    )
    msg.attach_alternative("<p>HTML body</p>", "text/html")

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        sent = msg.send()

    assert sent == 1
    assert captured["url"] == BREVO_TRANSACTIONAL_URL
    assert captured["headers"].get("Api-key") == "xkeysib-test-key"
    assert captured["body"]["textContent"] == "Plain body"
    assert captured["body"]["htmlContent"] == "<p>HTML body</p>"
    assert captured["body"]["replyTo"] == {"email": "support@dau.ac.in"}
    assert getattr(msg, "brevo_message_id") == "<ok-1>"


@override_settings(
    EMAIL_BACKEND="apps.common.email_backend.BrevoHTTPSEmailBackend",
    BREVO_API_KEY="",
    EMAIL_DELIVERY_ENABLED=True,
)
def test_brevo_missing_api_key_raises():
    with pytest.raises(BrevoEmailError, match="BREVO_API_KEY"):
        send_mail("Sub", "Body", "noreply@dau.ac.in", ["a@dau.ac.in"], fail_silently=False)


@override_settings(
    EMAIL_BACKEND="apps.common.email_backend.BrevoHTTPSEmailBackend",
    BREVO_API_KEY="xkeysib-test",
    BREVO_SENDER_EMAIL="noreply@dau.ac.in",
    EMAIL_DELIVERY_ENABLED=False,
)
def test_brevo_disabled_skips_send():
    with patch("urllib.request.urlopen") as mock_open:
        sent = send_mail("Sub", "Body", "noreply@dau.ac.in", ["a@dau.ac.in"])
    assert sent == 0
    mock_open.assert_not_called()


@override_settings(
    EMAIL_BACKEND="apps.common.email_backend.BrevoHTTPSEmailBackend",
    BREVO_API_KEY="xkeysib-test",
    BREVO_SENDER_EMAIL="noreply@dau.ac.in",
    BREVO_MAX_RETRIES=1,
    EMAIL_DELIVERY_ENABLED=True,
    EMAIL_STAGING_MODE=False,
)
def test_brevo_retries_429_and_does_not_retry_timeout():
    err_429 = urllib.error.HTTPError(BREVO_TRANSACTIONAL_URL, 429, "Too Many Requests", {}, io.BytesIO(b""))
    with patch("time.sleep"), patch("urllib.request.urlopen", side_effect=[err_429, _FakeResponse(201)]) as mock_open:
        sent = send_mail("Sub", "Body", "noreply@dau.ac.in", ["a@dau.ac.in"])
    assert sent == 1
    assert mock_open.call_count == 2

    with patch("urllib.request.urlopen", side_effect=TimeoutError("timed out")) as mock_timeout:
        with pytest.raises(BrevoEmailError, match="timed out"):
            send_mail("Sub", "Body", "noreply@dau.ac.in", ["a@dau.ac.in"], fail_silently=False)
    assert mock_timeout.call_count == 1


@override_settings(
    EMAIL_BACKEND="apps.common.email_backend.BrevoHTTPSEmailBackend",
    BREVO_API_KEY="xkeysib-test",
    BREVO_SENDER_EMAIL="noreply@dau.ac.in",
    EMAIL_DELIVERY_ENABLED=True,
    EMAIL_STAGING_MODE=True,
    EMAIL_STAGING_ALLOWLIST=["allowed@dau.ac.in"],
    EMAIL_STAGING_REDIRECT_TO="",
)
def test_brevo_staging_allowlist_filters_recipients():
    with patch("urllib.request.urlopen", return_value=_FakeResponse(201)) as mock_open:
        sent_blocked = send_mail("Sub", "Body", "noreply@dau.ac.in", ["real@dau.ac.in"])
        assert sent_blocked == 0
        mock_open.assert_not_called()

        sent_ok = send_mail("Sub", "Body", "noreply@dau.ac.in", ["allowed@dau.ac.in"])
        assert sent_ok == 1
        assert mock_open.call_count == 1


@pytest.mark.django_db
@override_settings(
    EMAIL_BACKEND="apps.common.email_backend.BrevoHTTPSEmailBackend",
    BREVO_API_KEY="xkeysib-test",
    BREVO_SENDER_EMAIL="noreply@dau.ac.in",
    EMAIL_DELIVERY_ENABLED=True,
    EMAIL_STAGING_MODE=False,
    SCHEDULER_AUTH_SECRET="cron-secret-123",
)
def test_reminder_scheduler_and_duplicate_prevention():
    today = timezone.localdate()
    user = User.objects.create_user(username="rem_u", email="202401001@dau.ac.in", password="pw")
    PreparationTask.objects.create(user=user, title="Due Task", due_date=today, is_completed=False)
    PreparationTask.objects.create(user=user, title="Done Task", due_date=today, is_completed=True)
    PreparationTask.objects.create(user=user, title="Future Task", due_date=today + timedelta(days=3), is_completed=False)

    c = Client()
    assert c.post("/api/v1/workspace/reminders/dispatch/").status_code == 403
    assert c.post("/api/v1/workspace/reminders/dispatch/", HTTP_X_SCHEDULER_SECRET="wrong").status_code == 403

    with patch("urllib.request.urlopen", return_value=_FakeResponse(201)) as mock_open:
        resp = c.post("/api/v1/workspace/reminders/dispatch/", HTTP_X_SCHEDULER_SECRET="cron-secret-123")
        assert resp.status_code == 200
        assert mock_open.call_count == 1

        # Second run same day with dedupe_daily must not send duplicate reminder
        call_command("send_task_reminders", dedupe_daily=True)
        assert mock_open.call_count == 1


@pytest.mark.django_db
@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    FRONTEND_BASE_URL="https://campusprep.example.edu",
)
def test_reminder_html_personalization_and_escaping():
    from django.core import mail
    from apps.workspace.reminders import send_pending_task_reminder

    u_full = User.objects.create_user(
        username="CampusExplorer_1",
        email="202401010@dau.ac.in",
        password="pw",
        first_name="Aman",
        last_name="Rohera",
    )
    PreparationTask.objects.create(
        user=u_full,
        title="<script>alert(1)</script> Graphs",
        company_name="Google",
        is_important=True,
        due_date=timezone.localdate(),
    )
    sent, _ = send_pending_task_reminder(u_full)
    assert sent is True
    msg = mail.outbox[-1]
    assert "Hi Aman Rohera," in msg.body
    assert "https://campusprep.example.edu/workspace" in msg.body
    html_alt = msg.alternatives[0][0]
    assert "Hi Aman Rohera," in html_alt
    assert "<script>" not in html_alt
    assert "&lt;script&gt;alert(1)&lt;/script&gt; Graphs" in html_alt
    assert 'href="https://campusprep.example.edu/workspace"' in html_alt
    assert "CampusExplorer_1" not in html_alt

    u_anon = User.objects.create_user(
        username="CampusExplorer_2",
        email="202401011@dau.ac.in",
        password="pw",
        first_name="   ",
        last_name="",
    )
    PreparationTask.objects.create(user=u_anon, title="DP Practice")
    send_pending_task_reminder(u_anon)
    assert "Hi there," in mail.outbox[-1].body
    assert "Hi there," in mail.outbox[-1].alternatives[0][0]
    assert "CampusExplorer_2" not in mail.outbox[-1].alternatives[0][0]
