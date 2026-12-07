import json

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

from apps.common.api_views import _public_author, _require_auth
from apps.common.enums import PUBLIC_VISIBLE_STATUSES, PublicationStatus
from apps.resources.models import PreparationResource


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def resources_collection(request):
    if request.method == "GET":
        qs = PreparationResource.objects.filter(status__in=PUBLIC_VISIBLE_STATUSES).select_related("author")
        topic = (request.GET.get("topic") or "").strip()
        search = (request.GET.get("search") or "").strip()
        if topic and topic != "ALL":
            qs = qs.filter(resource_type=topic)
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(content__icontains=search) | Q(tags__icontains=search))
        return JsonResponse({
            "resources": [
                {
                    "id": str(r.id),
                    "title": r.title,
                    "url": r.url,
                    "topic": r.resource_type,
                    "description": r.content,
                    "companyId": None,
                    "companyName": None,
                    "author": _public_author(r.author, reveal_identity=r.reveal_identity),
                    "status": r.status,
                    "tags": [t.strip() for t in r.tags.split(",") if t.strip()],
                }
                for r in qs[:50]
            ]
        })

    user = _require_auth(request)
    if not user or not user.is_verified_contributor:
        return JsonResponse({"error": "Verified @dau.ac.in contributor required"}, status=403)
    try:
        body = json.loads(request.body)
        title = (body.get("title") or "").strip()
        url = (body.get("url") or "").strip()
        resource_type = (body.get("topic") or body.get("resourceType") or "GUIDE").strip()
        content = (body.get("description") or body.get("content") or "").strip()
        tags = (body.get("tags") or "").strip() if isinstance(body.get("tags"), str) else ",".join(body.get("tags") or [])
        if not title or not url:
            return JsonResponse({"error": "Title and URL are required."}, status=400)
        try:
            URLValidator()(url)
        except DjangoValidationError:
            return JsonResponse({"error": "Enter a valid resource URL."}, status=400)
        res = PreparationResource.objects.create(
            title=title,
            url=url,
            resource_type=resource_type,
            content=content,
            tags=tags,
            author=user,
            status=PublicationStatus.PENDING,
        )
        return JsonResponse({"id": str(res.id), "status": res.status}, status=201)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)
