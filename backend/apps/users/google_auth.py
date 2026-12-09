"""Google Workspace affiliation and local account provisioning."""
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Q
from re import fullmatch
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token

from .models import User


def verify_google_credential(credential):
    """Protected boundary: isolates Google OAuth2 ID token verification from ORM/provisioning."""
    if not settings.GOOGLE_CLIENT_ID:
        raise RuntimeError("Google client ID missing")
    return verify_oauth2_token(credential, Request(), settings.GOOGLE_CLIENT_ID)


def authenticate_google(credential):
    claims = verify_google_credential(credential)
    email = claims.get("email")
    subject = claims.get("sub")
    if (claims.get("hd") != settings.INSTITUTION_DOMAIN or claims.get("email_verified") is not True
            or not isinstance(email, str) or not isinstance(subject, str)
            or not 0 < len(subject) <= 255):
        raise PermissionDenied
    email = email.lower()
    try:
        validate_email(email)
    except ValidationError as exc:
        raise PermissionDenied from exc
    if email.rpartition("@")[2] != settings.INSTITUTION_DOMAIN:
        raise PermissionDenied
    try:
        with transaction.atomic():
            local_part = email.partition("@")[0]
            student_id = local_part if fullmatch(r"[0-9]+", local_part) else None
            identities = Q(email__iexact=email)
            if student_id:
                identities |= Q(student_id=student_id)
            existing = User.objects.select_for_update().filter(identities).exclude(google_sub=subject).first()
            if existing:
                if existing.google_sub is None and existing.password and existing.has_usable_password():
                    if not existing.is_active or existing.is_banned:
                        raise PermissionDenied("This account is inactive or suspended.")
                    existing.google_sub = subject
                    existing.email = email
                    existing.is_verified_contributor = True
                    existing.save(update_fields=["google_sub", "email", "is_verified_contributor"])
                    return existing
                raise PermissionDenied("DAU sign-in denied.")
            user, created = User.objects.select_for_update().get_or_create(
                google_sub=subject,
                defaults=dict(email=email,
                              student_id=student_id, password=make_password(None),
                              first_name=(claims.get("given_name") or "")[:150],
                              last_name=(claims.get("family_name") or "")[:150],
                              is_verified_contributor=True))
            if not user.is_active or user.is_banned:
                raise PermissionDenied
            if not created:
                user.email = email
                user.is_verified_contributor = True
                user.save(update_fields=["email", "is_verified_contributor"])
            return user
    except IntegrityError as exc:
        raise PermissionDenied from exc
