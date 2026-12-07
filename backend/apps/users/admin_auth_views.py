import json

from django.contrib.auth import authenticate, login, logout
from django.core.cache import cache
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST


def _admin_payload(user):
    if not user.is_authenticated or not user.is_active or user.is_banned:
        return None
    if not (user.is_administrator or user.is_superuser):
        return None
    return {
        "id": str(user.pk),
        "username": user.username,
        "email": user.email,
        "fullName": f"{user.first_name} {user.last_name}".strip() or user.username,
        "isSuperAdmin": bool(user.is_superuser),
        "isPlacementCellAdmin": bool(user.is_administrator),
        "role": "SUPER_ADMINISTRATOR" if user.is_superuser else "ADMINISTRATOR",
    }


@never_cache
@require_GET
def admin_me(request):
    return JsonResponse({"admin": _admin_payload(request.user), "csrfToken": get_token(request)})


@never_cache
@require_POST
@csrf_protect
def admin_login(request):
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    username = (body.get("username") or "").strip() if isinstance(body, dict) else ""
    password = body.get("password") or "" if isinstance(body, dict) else ""
    if not username or not password:
        return JsonResponse({"error": "Username and password are required"}, status=400)

    ip = request.META.get("REMOTE_ADDR", "unknown")
    throttle_key = f"admin_login_attempts:{ip}:{username}"
    attempts = cache.get(throttle_key, 0)
    if attempts >= 5:
        return JsonResponse({"error": "Too many login attempts. Try again in 5 minutes."}, status=429)

    user = authenticate(request, username=username, password=password)
    if user is None or not user.is_active or user.is_banned or not (user.is_administrator or user.is_superuser):
        cache.set(throttle_key, attempts + 1, timeout=300)
        return JsonResponse({"error": "Invalid administrator credentials"}, status=403)

    cache.delete(throttle_key)
    login(request, user)
    return JsonResponse({"admin": _admin_payload(user), "csrfToken": get_token(request)})


@never_cache
@require_POST
@csrf_protect
def admin_logout(request):
    logout(request)
    return JsonResponse({"admin": None, "csrfToken": get_token(request)})
