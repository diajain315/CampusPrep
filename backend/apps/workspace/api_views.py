import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.workspace.models import Bookmark, PreparationTask
from apps.workspace.reminders import send_pending_task_reminder

VALID_CATEGORIES = {code for code, _ in PreparationTask.CATEGORY_CHOICES}


def _require_auth(request):
    u = request.user
    if not u.is_authenticated or not u.is_active or u.is_banned:
        return None
    return u


def _serialize_task(t, user_id):
    return {
        "id": str(t.id),
        "userId": str(user_id),
        "title": t.title,
        "category": t.category,
        "isCompleted": t.is_completed,
        "isImportant": t.is_important,
        "reminderEnabled": t.reminder_enabled,
        "lastRemindedAt": t.last_reminded_at.isoformat() if t.last_reminded_at else None,
        "targetDate": t.due_date.isoformat() if t.due_date else None,
        "companyName": t.company_name or None,
        "createdAt": t.created_at.isoformat() if t.created_at else None,
    }


@never_cache
@require_GET
def workspace_overview(request):
    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    tasks = PreparationTask.objects.filter(user=user).order_by(
        "is_completed", "-is_important", "due_date", "-created_at"
    )
    bookmarks = Bookmark.objects.filter(user=user).order_by("-created_at")
    return JsonResponse({
        "tasks": [_serialize_task(t, user.pk) for t in tasks],
        "bookmarks": [
            {
                "id": str(b.id),
                "contentType": b.content_type,
                "objectId": str(b.object_id),
                "title": b.title,
                "subtitle": b.subtitle,
                "link": b.link,
                "createdAt": b.created_at.isoformat(),
                "userId": str(user.pk),
            }
            for b in bookmarks
        ],
    })


@never_cache
@require_POST
@csrf_protect
def workspace_create_task(request):
    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    try:
        body = json.loads(request.body)
        title = (body.get("title") or "").strip()
        if not title:
            return JsonResponse({"error": "Task title is required."}, status=400)
        category = (body.get("category") or "DSA").strip()
        if category not in VALID_CATEGORIES:
            category = "DSA"
        raw_date = body.get("targetDate")
        due_date = None
        if raw_date:
            due_date = parse_date(str(raw_date).strip())
            if due_date is None:
                return JsonResponse({"error": "Invalid targetDate format (expected YYYY-MM-DD)."}, status=400)
        task = PreparationTask.objects.create(
            user=user,
            title=title[:255],
            category=category,
            company_name=(body.get("companyName") or "").strip()[:150],
            due_date=due_date,
            is_important=bool(body.get("isImportant", False)),
            reminder_enabled=bool(body.get("reminderEnabled", False)),
        )
        return JsonResponse(_serialize_task(task, user.pk), status=201)
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@never_cache
@require_http_methods(["PATCH", "DELETE"])
@csrf_protect
def workspace_task_detail(request, task_id):
    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    task = get_object_or_404(PreparationTask, pk=task_id, user=user)
    if request.method == "DELETE":
        task.delete()
        return JsonResponse({"deleted": True})

    body = {}
    if request.body:
        try:
            body = json.loads(request.body) or {}
        except (json.JSONDecodeError, TypeError):
            return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    if not body:
        task.is_completed = not task.is_completed
        task.save(update_fields=["is_completed", "updated_at"])
        return JsonResponse(_serialize_task(task, user.pk))

    update_fields = ["updated_at"]
    if "isCompleted" in body:
        task.is_completed = bool(body["isCompleted"])
        update_fields.append("is_completed")
    if "isImportant" in body:
        task.is_important = bool(body["isImportant"])
        update_fields.append("is_important")
    if "reminderEnabled" in body:
        task.reminder_enabled = bool(body["reminderEnabled"])
        update_fields.append("reminder_enabled")
    if "targetDate" in body:
        raw_date = body["targetDate"]
        if raw_date:
            parsed_date = parse_date(str(raw_date).strip())
            if parsed_date is None:
                return JsonResponse({"error": "Invalid targetDate format (expected YYYY-MM-DD)."}, status=400)
            task.due_date = parsed_date
        else:
            task.due_date = None
        update_fields.append("due_date")
    if "title" in body and (body["title"] or "").strip():
        task.title = body["title"].strip()[:255]
        update_fields.append("title")
    if "companyName" in body:
        task.company_name = (body["companyName"] or "").strip()[:150]
        update_fields.append("company_name")
    if "category" in body and body["category"] in VALID_CATEGORIES:
        task.category = body["category"]
        update_fields.append("category")

    task.save(update_fields=list(dict.fromkeys(update_fields)))
    return JsonResponse(_serialize_task(task, user.pk))


@never_cache
@require_POST
@csrf_protect
def workspace_toggle_bookmark(request):
    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    try:
        body = json.loads(request.body)
        raw_ct = body["contentType"]
        ct = "CAMPUS_DRIVE" if raw_ct == "DRIVE" else raw_ct
        obj_id = int(body["objectId"])
        existing = Bookmark.objects.filter(user=user, content_type=ct, object_id=obj_id).first()
        if existing:
            existing.delete()
            return JsonResponse({"bookmarked": False})
        Bookmark.objects.create(
            user=user,
            content_type=ct,
            object_id=obj_id,
            title=(body.get("title") or "")[:255],
            subtitle=(body.get("subtitle") or "")[:255],
            link=(body.get("link") or "")[:300],
        )
        return JsonResponse({"bookmarked": True})
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@never_cache
@require_POST
@csrf_protect
def workspace_send_reminder(request):
    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    task_id = None
    if request.body:
        try:
            body = json.loads(request.body) or {}
            raw_tid = body.get("taskId")
            if raw_tid is not None:
                task_id = int(raw_tid)
        except (json.JSONDecodeError, TypeError, ValueError):
            return JsonResponse({"error": "Invalid task ID."}, status=400)

    try:
        sent, payload = send_pending_task_reminder(user, task_id=task_id)
    except Exception as exc:
        return JsonResponse({"error": f"Failed to dispatch reminder: {exc}"}, status=500)

    if not sent and payload.get("error"):
        return JsonResponse(payload, status=400)
    return JsonResponse(payload)


@never_cache
@require_POST
@csrf_exempt
def dispatch_scheduled_reminders(request):
    import hmac
    from django.conf import settings
    from django.core.management import call_command

    expected = (getattr(settings, "SCHEDULER_AUTH_SECRET", "") or "").strip()
    provided = (request.headers.get("X-Scheduler-Secret") or "").strip()
    if not expected or not provided or not hmac.compare_digest(expected, provided):
        return JsonResponse({"error": "Unauthorized scheduler request"}, status=403)
    call_command("send_task_reminders", dedupe_daily=True)
    return JsonResponse({"ok": True})
