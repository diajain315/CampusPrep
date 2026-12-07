from __future__ import annotations

import json
import logging
import socket
import time
import urllib.error
import urllib.request
from email.utils import parseaddr
from typing import Any

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.message import EmailMessage, EmailMultiAlternatives

logger = logging.getLogger(__name__)

BREVO_TRANSACTIONAL_URL = "https://api.brevo.com/v3/smtp/email"
RETRYABLE_HTTP_CODES = {429, 500, 502, 503, 504}


class BrevoEmailError(Exception):
    """Raised when Brevo HTTPS email delivery fails and fail_silently=False."""


def _parse_sender(from_email: str | None, default_email: str, default_name: str) -> dict[str, str]:
    raw = (from_email or "").strip()
    if raw:
        name, addr = parseaddr(raw)
        if addr:
            return {"email": addr, "name": name or default_name}
    return {"email": default_email, "name": default_name}


def _apply_staging_policy(recipients: list[str]) -> list[str]:
    staging_mode = bool(getattr(settings, "EMAIL_STAGING_MODE", False))
    if not staging_mode:
        return recipients
    redirect_to = (getattr(settings, "EMAIL_STAGING_REDIRECT_TO", "") or "").strip()
    if redirect_to:
        return [redirect_to]
    allowlist = {
        e.strip().lower()
        for e in (getattr(settings, "EMAIL_STAGING_ALLOWLIST", []) or [])
        if isinstance(e, str) and e.strip()
    }
    return [r for r in recipients if r.strip().lower() in allowlist]


class BrevoHTTPSEmailBackend(BaseEmailBackend):
    """
    Django EmailBackend using Brevo Transactional Email HTTPS REST API (port 443).
    """

    def __init__(self, fail_silently: bool = False, **kwargs: Any) -> None:
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_url = BREVO_TRANSACTIONAL_URL
        self.max_retries = int(getattr(settings, "BREVO_MAX_RETRIES", 2))

    def send_messages(self, email_messages: list[EmailMessage]) -> int:
        if not email_messages:
            return 0
        if not getattr(settings, "EMAIL_DELIVERY_ENABLED", True):
            logger.info("Email delivery disabled via EMAIL_DELIVERY_ENABLED=False.")
            return 0

        api_key = (getattr(settings, "BREVO_API_KEY", "") or "").strip()
        if not api_key:
            err = BrevoEmailError("BREVO_API_KEY is not configured.")
            if not self.fail_silently:
                raise err
            logger.warning("Brevo email skipped: BREVO_API_KEY is missing.")
            return 0

        sender_email = (
            getattr(settings, "BREVO_SENDER_EMAIL", "") or getattr(settings, "DEFAULT_FROM_EMAIL", "") or ""
        ).strip()
        if not sender_email:
            err = BrevoEmailError("BREVO_SENDER_EMAIL / DEFAULT_FROM_EMAIL is not configured.")
            if not self.fail_silently:
                raise err
            logger.warning("Brevo email skipped: sender email is missing.")
            return 0

        sender_name = (getattr(settings, "BREVO_SENDER_NAME", "CampusPrep") or "CampusPrep").strip()
        timeout = float(getattr(settings, "BREVO_REQUEST_TIMEOUT", 10.0))

        sent_count = 0
        for message in email_messages:
            try:
                if self._send_single(message, api_key, sender_email, sender_name, timeout):
                    sent_count += 1
            except Exception as exc:
                if not self.fail_silently:
                    if isinstance(exc, BrevoEmailError):
                        raise
                    raise BrevoEmailError(str(exc)) from exc
        return sent_count

    def _send_single(
        self,
        message: EmailMessage,
        api_key: str,
        sender_email: str,
        sender_name: str,
        timeout: float,
    ) -> bool:
        to_list = _apply_staging_policy(list(message.to or []))
        if not to_list:
            logger.info("Brevo email skipped: no permitted recipients after staging policy.")
            return False

        payload: dict[str, Any] = {
            "sender": _parse_sender(message.from_email, sender_email, sender_name),
            "to": [{"email": addr} for addr in to_list],
            "subject": message.subject or "",
        }

        if message.cc:
            cc_list = _apply_staging_policy(list(message.cc))
            if cc_list:
                payload["cc"] = [{"email": addr} for addr in cc_list]
        if message.bcc:
            bcc_list = _apply_staging_policy(list(message.bcc))
            if bcc_list:
                payload["bcc"] = [{"email": addr} for addr in bcc_list]
        if message.reply_to:
            payload["replyTo"] = {"email": message.reply_to[0]}

        html_content = None
        if isinstance(message, EmailMultiAlternatives):
            for content, mimetype in message.alternatives:
                if mimetype == "text/html":
                    html_content = content
                    break
        if getattr(message, "content_subtype", "plain") == "html":
            html_content = message.body
        else:
            payload["textContent"] = message.body or ""

        if html_content:
            payload["htmlContent"] = html_content

        data = json.dumps(payload).encode("utf-8")
        headers = {
            "accept": "application/json",
            "content-type": "application/json",
            "api-key": api_key,
        }

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            req = urllib.request.Request(self.api_url, data=data, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    raw_body = resp.read().decode("utf-8") or "{}"
                    parsed = json.loads(raw_body)
                    message_id = parsed.get("messageId")
                    setattr(message, "brevo_message_id", message_id)
                    logger.info(
                        "Brevo accepted email (status=%s, messageId=%s, recipients=%d).",
                        resp.status,
                        message_id,
                        len(to_list),
                    )
                    return True
            except urllib.error.HTTPError as exc:
                status = exc.code
                if status in RETRYABLE_HTTP_CODES and attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise BrevoEmailError(f"Brevo API HTTP {status}") from exc
            except (TimeoutError, socket.timeout) as exc:
                # Ambiguous outcome: do NOT retry to avoid duplicate emails.
                raise BrevoEmailError("Brevo API request timed out (ambiguous outcome, not retried).") from exc
            except urllib.error.URLError as exc:
                if isinstance(exc.reason, (TimeoutError, socket.timeout)):
                    raise BrevoEmailError("Brevo API request timed out (ambiguous outcome, not retried).") from exc
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(0.5 * (attempt + 1))
                    continue
                raise BrevoEmailError(f"Brevo network error: {exc.reason}") from exc

        raise BrevoEmailError(f"Brevo delivery failed: {last_exc}")
