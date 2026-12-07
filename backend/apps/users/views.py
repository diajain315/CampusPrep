import json
from re import fullmatch

from django.conf import settings
from django.contrib.auth import login, logout
from django.contrib.auth.hashers import make_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from google.auth.exceptions import GoogleAuthError, TransportError

from .google_auth import authenticate_google
from .models import User
from .services import admin_correct_user_name, update_user_name_once


def _serialize_private_profile(user):
    roles = [
        (user.is_superuser or user.is_administrator, "ADMINISTRATOR"),
        (user.is_staff or user.is_moderator, "MODERATOR"),
        (user.is_alumni_qualified, "ALUMNI_CONTRIBUTOR"),
        (user.is_verified_contributor, "VERIFIED_CONTRIBUTOR"),
    ]
    return dict(
        id=str(user.pk),
        email=user.email,
        stablePseudonym=user.username,
        firstName=user.first_name or "",
        lastName=user.last_name or "",
        fullName=f"{user.first_name} {user.last_name}".strip(),
        studentId=user.student_id,
        batchYear=user.batch_year,
        affiliationLabel="Dhirubhai Ambani University (DAU)" if user.is_verified_contributor else "Unverified",
        role=next((role for enabled, role in roles if enabled), "REGISTERED_USER"),
        is_verified_contributor=user.is_verified_contributor,
        isAlumniQualified=user.is_alumni_qualified,
        isModerator=bool(user.is_moderator or user.is_staff),
        isAdministrator=bool(user.is_administrator or user.is_superuser),
        nameUpdatedAt=user.name_updated_at.isoformat() if user.name_updated_at else None,
        canEditName=user.name_updated_at is None,
    )


def _is_portal_user(user):
    if not user or not user.is_authenticated:
        return False
    domain = getattr(settings, "INSTITUTION_DOMAIN", "dau.ac.in")
    has_institutional_email = bool(user.email and user.email.lower().endswith(f"@{domain}"))
    return bool(user.google_sub or has_institutional_email)


def session_response(request, status=200):
    user = request.user
    profile = None
    if _is_portal_user(user):
        if user.is_banned or not user.is_active:
            logout(request)
        else:
            profile = _serialize_private_profile(user)
    return JsonResponse({"user": profile, "csrfToken": get_token(request)}, status=status)


@never_cache
@require_GET
def current_user(request):
    return session_response(request)


@never_cache
@require_POST
@csrf_protect
def google_login(request):
    try:
        body = json.loads(request.body)
        credential = body.get("credential") if isinstance(body, dict) else None
        if not isinstance(credential, str) or not credential or len(credential) > 16384:
            raise ValueError
        user = authenticate_google(credential)
    except (TransportError, RuntimeError):
        return JsonResponse({"error": "Sign-in unavailable"}, status=503)
    except (ValueError, GoogleAuthError):
        return JsonResponse({"error": "DAU sign-in denied"}, status=403)
    except PermissionDenied as exc:
        return JsonResponse({"error": str(exc) or "DAU sign-in denied"}, status=403)
    if user.student_id and not user.academic_programme_id:
        user.save()
    login(request, user)
    return session_response(request)


@never_cache
@require_POST
@csrf_protect
def email_register(request):
    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)
    if not isinstance(body, dict):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    domain = getattr(settings, "INSTITUTION_DOMAIN", "dau.ac.in")
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    first_name = (body.get("firstName") or body.get("first_name") or "").strip()[:150]
    last_name = (body.get("lastName") or body.get("last_name") or "").strip()[:150]

    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({"error": f"Enter a valid @{domain} email address."}, status=400)

    if email.rpartition("@")[2] != domain:
        return JsonResponse({"error": f"Registration requires an institutional @{domain} email address."}, status=403)

    if not isinstance(password, str) or len(password) < 8:
        return JsonResponse({"error": "Password must be at least 8 characters long."}, status=400)

    local_part = email.partition("@")[0]
    student_id = local_part if fullmatch(r"[0-9]+", local_part) else None

    try:
        with transaction.atomic():
            identities = Q(email__iexact=email)
            if student_id:
                identities |= Q(student_id=student_id)
            existing = User.objects.filter(identities).first()
            if existing:
                if existing.google_sub and (not existing.password or not existing.has_usable_password()):
                    return JsonResponse(
                        {"error": "This @dau.ac.in account is linked to Google Sign-In. Please sign in with Google below."},
                        status=409,
                    )
                return JsonResponse({"error": "An account with this @dau.ac.in email already exists. Please sign in."}, status=409)

            user = User.objects.create(
                email=email,
                password=make_password(password),
                first_name=first_name,
                last_name=last_name,
                student_id=student_id,
                is_verified_contributor=True,
            )
    except IntegrityError:
        return JsonResponse({"error": "An account with this @dau.ac.in email already exists. Please sign in."}, status=409)

    return session_response(request, status=201)


@never_cache
@require_POST
@csrf_protect
def email_login(request):
    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)
    if not isinstance(body, dict):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    if not email or not isinstance(password, str) or not password:
        return JsonResponse({"error": "Email and password are required."}, status=400)

    domain = getattr(settings, "INSTITUTION_DOMAIN", "dau.ac.in")
    if email.rpartition("@")[2] != domain:
        return JsonResponse({"error": f"Sign in with your institutional @{domain} email address."}, status=403)

    user = User.objects.filter(email__iexact=email).first()
    if not user:
        return JsonResponse(
            {"error": "Account not found for this @dau.ac.in email. Please register first."},
            status=404,
        )
    if not user.password or not user.has_usable_password():
        return JsonResponse(
            {"error": "This account uses Google Sign-In. Please sign in with Google below."},
            status=401,
        )
    if not user.check_password(password):
        return JsonResponse(
            {"error": "Invalid email or password. Please check your sign-in details."},
            status=401,
        )
    if not user.is_active or user.is_banned:
        return JsonResponse({"error": "This account is inactive or suspended."}, status=403)

    if user.student_id and not user.academic_programme_id:
        user.save()
    login(request, user)
    return session_response(request)


@never_cache
@require_POST
@csrf_protect
def sign_out(request):
    logout(request)
    return session_response(request)


@never_cache
@require_http_methods(["GET", "PATCH"])
@csrf_protect
def profile_detail(request):
    user = request.user
    if not _is_portal_user(user) or user.is_banned or not user.is_active:
        return JsonResponse({"error": "Authentication required"}, status=401)
    if request.method == "GET":
        return JsonResponse({"user": _serialize_private_profile(user)})
    try:
        body = json.loads(request.body)
        if not isinstance(body, dict):
            raise ValidationError("Invalid JSON payload.")
        first_name = body.get("firstName", body.get("first_name"))
        last_name = body.get("lastName", body.get("last_name"))
        updated_user = update_user_name_once(user, first_name, last_name)
    except (json.JSONDecodeError, ValidationError) as exc:
        msg = exc.messages[0] if hasattr(exc, "messages") and exc.messages else str(exc)
        return JsonResponse({"error": msg}, status=400)
    except PermissionDenied as exc:
        return JsonResponse({"error": str(exc)}, status=403)
    return JsonResponse({"user": _serialize_private_profile(updated_user)})


@never_cache
@require_http_methods(["PATCH"])
@csrf_protect
def admin_correct_name(request, user_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required"}, status=401)
    if not (request.user.is_administrator or request.user.is_superuser):
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    target_user = get_object_or_404(User, pk=user_id)
    try:
        body = json.loads(request.body)
        if not isinstance(body, dict):
            raise ValidationError("Invalid JSON payload.")
        first_name = body.get("firstName", body.get("first_name"))
        last_name = body.get("lastName", body.get("last_name"))
        reason = body.get("reason", "")
        updated_user = admin_correct_user_name(request.user, target_user, first_name, last_name, reason)
    except (json.JSONDecodeError, ValidationError) as exc:
        msg = exc.messages[0] if hasattr(exc, "messages") and exc.messages else str(exc)
        return JsonResponse({"error": msg}, status=400)
    except PermissionDenied as exc:
        return JsonResponse({"error": str(exc)}, status=403)
    return JsonResponse({"user": _serialize_private_profile(updated_user)})
