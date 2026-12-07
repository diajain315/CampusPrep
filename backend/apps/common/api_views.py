from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET


def _public_author(author, *, reveal_identity=False):
    base = {
        "stablePseudonym": author.username,
        "affiliationLabel": "Dhirubhai Ambani University (DAU)" if author.is_verified_contributor else "Registered User",
    }
    if reveal_identity and author.first_name and author.last_name:
        base["displayName"] = f"{author.first_name} {author.last_name}".strip()
        if author.student_id:
            base["studentId"] = author.student_id
    return base


def _require_auth(request):
    u = request.user
    if not u.is_authenticated or not u.is_active or u.is_banned:
        return None
    return u


def _require_admin(request):
    u = _require_auth(request)
    if not u or not (u.is_administrator or u.is_superuser):
        return None
    return u


@never_cache
@require_GET
def health_check(request):
    return JsonResponse({"status": "ok", "service": "campusprep-api"})
