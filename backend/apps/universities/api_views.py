import json

from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST

from apps.common.api_views import _require_admin
from apps.universities.models import AcademicProgramme
from apps.users.models import AdminAuditLog


@never_cache
@require_GET
def list_programmes(request):
    qs = AcademicProgramme.objects.filter(is_active=True).order_by("name")
    return JsonResponse({
        "programmes": [
            {
                "id": p.id,
                "name": p.name,
                "code": p.code,
                "durationYears": p.duration_years,
                "degreeLevel": p.degree_level,
            }
            for p in qs
        ]
    })


@never_cache
@require_POST
@csrf_protect
def admin_create_programme(request):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    try:
        body = json.loads(request.body)
        prog = AcademicProgramme.objects.create(
            name=body["name"].strip(),
            code=body["code"].strip().upper(),
            duration_years=int(body["durationYears"]),
            degree_level=body.get("degreeLevel", "UNDERGRADUATE"),
            is_active=bool(body.get("isActive", True)),
        )
        AdminAuditLog.objects.create(
            actor=admin_user,
            action="CREATE_ACADEMIC_PROGRAMME",
            target_type="AcademicProgramme",
            target_id=str(prog.pk),
            details={"code": prog.code, "duration_years": prog.duration_years},
        )
        return JsonResponse({"id": prog.id, "code": prog.code, "name": prog.name}, status=201)
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)
