import logging

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from .models import User

IDENTITY_CONSENT = "Show my name and student ID, when available, publicly on this contribution."
audit_logger = logging.getLogger("apps.users.audit")


def set_identity_visibility(content, actor, *, reveal, consent=False):
    if not actor.is_authenticated or actor.pk != content.author_id:
        raise PermissionDenied("Only the owner can change identity visibility.")
    if type(reveal) is not bool or (reveal and consent is not True):
        raise ValidationError(IDENTITY_CONSENT)
    if reveal and (not (actor.first_name or "").strip() or not (actor.last_name or "").strip()):
        raise ValidationError("Confirm your first and last name in your profile before revealing your identity.")
    content.reveal_identity = reveal
    content.save(update_fields=["reveal_identity"])


def _clean_name_parts(first_name, last_name):
    first = (first_name or "").strip() if isinstance(first_name, str) else ""
    last = (last_name or "").strip() if isinstance(last_name, str) else ""
    if not first or not last:
        raise ValidationError("Both first name and last name are required.")
    if len(first) > 150 or len(last) > 150:
        raise ValidationError("First and last name must be 150 characters or fewer.")
    return first, last


def update_user_name_once(user, first_name, last_name):
    if not user or not user.is_authenticated:
        raise PermissionDenied("Authentication required.")
    first, last = _clean_name_parts(first_name, last_name)
    now = timezone.now()
    with transaction.atomic():
        updated = User.objects.filter(
            pk=user.pk,
            name_updated_at__isnull=True,
        ).update(
            first_name=first,
            last_name=last,
            name_updated_at=now,
        )
        if updated == 0:
            raise PermissionDenied(
                "Your name has already been updated once. Contact an administrator for further corrections."
            )
    user.refresh_from_db(fields=["first_name", "last_name", "name_updated_at"])
    return user


def admin_correct_user_name(admin_user, target_user, first_name, last_name, reason=""):
    if not admin_user or not admin_user.is_authenticated or not (
        admin_user.is_administrator or admin_user.is_superuser
    ):
        raise PermissionDenied("Administrator privileges required.")
    first, last = _clean_name_parts(first_name, last_name)
    old_name = f"{target_user.first_name} {target_user.last_name}".strip()
    now = timezone.now()
    with transaction.atomic():
        target_user.first_name = first
        target_user.last_name = last
        if target_user.name_updated_at is None:
            target_user.name_updated_at = now
        target_user.save(update_fields=["first_name", "last_name", "name_updated_at"])
        audit_logger.info(
            "admin_name_correction admin_id=%s target_user_id=%s old_name=%r new_name=%r reason=%r",
            admin_user.pk,
            target_user.pk,
            old_name,
            f"{first} {last}",
            (reason or "").strip(),
        )
    return target_user
