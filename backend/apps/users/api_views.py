import json

from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.common.api_views import _require_admin, _require_auth
from apps.common.enums import PublicationStatus
from apps.companies.models import Company
from apps.drives.models import CampusDrive, RecruitmentCycle
from apps.experiences.models import InterviewExperience
from apps.moderation.models import ContentReport, ContentRevision
from apps.resources.models import PreparationResource
from apps.reviews.models import CompanyReview
from apps.universities.models import AcademicProgramme
from apps.users.models import AdminAuditLog, User


def _user_account_type(u):
    if u.is_superuser:
        return "SUPER_ADMINISTRATOR"
    if u.is_administrator:
        return "ADMINISTRATOR"
    if u.is_moderator:
        return "MODERATOR"
    if u.is_alumni_qualified:
        return "ALUMNI_CONTRIBUTOR"
    if u.is_verified_contributor:
        return "VERIFIED_CONTRIBUTOR"
    return "REGISTERED_USER"


@never_cache
@require_POST
@csrf_protect
def complete_onboarding(request):
    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    if user.academic_onboarding_completed_at is not None:
        return JsonResponse({"error": "Academic onboarding already completed. Contact an administrator for corrections."}, status=403)
    try:
        body = json.loads(request.body)
        prog_id = body.get("programmeId")
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"error": "Invalid payload"}, status=400)

    programme = get_object_or_404(AcademicProgramme, pk=prog_id, is_active=True)
    with transaction.atomic():
        user.academic_programme = programme
        user.academic_onboarding_completed_at = timezone.now()
        user.save(update_fields=["academic_programme", "academic_onboarding_completed_at"])
    return JsonResponse({
        "ok": True,
        "programme": {"id": programme.id, "name": programme.name, "code": programme.code, "durationYears": programme.duration_years},
        "expectedGraduationYear": user.expected_graduation_year,
    })


@never_cache
@require_GET
def admin_dashboard_summary(request):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)

    return JsonResponse({
        "stats": {
            "companies": Company.objects.count(),
            "programmes": AcademicProgramme.objects.count(),
            "cycles": RecruitmentCycle.objects.count(),
            "drives": CampusDrive.objects.count(),
            "experiences": InterviewExperience.objects.count(),
            "pendingModeration": (
                InterviewExperience.objects.filter(status=PublicationStatus.PENDING).count()
                + CompanyReview.objects.filter(status=PublicationStatus.PENDING).count()
                + PreparationResource.objects.filter(status=PublicationStatus.PENDING).count()
            ),
            "openReports": ContentReport.objects.filter(report_status="PENDING").count(),
            "pendingRevisions": ContentRevision.objects.filter(revision_status="PENDING_REVISION").count(),
            "users": User.objects.count(),
        },
        "auditLogs": [
            {
                "id": log.id,
                "action": log.action,
                "targetType": log.target_type,
                "targetId": log.target_id,
                "details": log.details,
                "createdAt": log.created_at.isoformat(),
            }
            for log in AdminAuditLog.objects.all()[:25]
        ],
    })


@never_cache
@require_GET
def admin_users_directory(request):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)

    qs = User.objects.select_related("academic_programme").order_by("-date_joined")
    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(username__icontains=q)
            | Q(email__icontains=q)
            | Q(student_id__icontains=q)
            | Q(first_name__icontains=q)
            | Q(last_name__icontains=q)
        )
    prog = (request.GET.get("programme") or "").strip()
    if prog and prog != "ALL":
        qs = qs.filter(academic_programme__code=prog)
    verified = (request.GET.get("verified") or "").strip()
    if verified == "VERIFIED":
        qs = qs.filter(is_verified_contributor=True)
    elif verified == "UNVERIFIED":
        qs = qs.filter(is_verified_contributor=False)
    status = (request.GET.get("status") or "").strip()
    if status == "BANNED":
        qs = qs.filter(is_banned=True)
    elif status == "ACTIVE":
        qs = qs.filter(is_banned=False, is_active=True)

    role_filter = (request.GET.get("role") or "").strip()
    if role_filter == "SUPER_ADMINISTRATOR":
        qs = qs.filter(is_superuser=True)
    elif role_filter == "ADMINISTRATOR":
        qs = qs.filter(Q(is_administrator=True) | Q(is_superuser=True))
    elif role_filter == "MODERATOR":
        qs = qs.filter(is_moderator=True)
    elif role_filter == "ALUMNI_CONTRIBUTOR":
        qs = qs.filter(is_alumni_qualified=True)
    elif role_filter == "STUDENT":
        qs = qs.filter(student_id__isnull=False)

    batch_filter = (request.GET.get("joiningBatch") or "").strip()
    grad_filter = (request.GET.get("graduationYear") or "").strip()
    all_items = list(qs)
    if batch_filter:
        all_items = [u for u in all_items if str(u.joining_batch or "") == batch_filter]
    if grad_filter:
        all_items = [u for u in all_items if str(u.expected_graduation_year or "") == grad_filter]

    page = max(1, int(request.GET.get("page", 1)))
    page_size = min(50, max(1, int(request.GET.get("pageSize", 20))))
    total = len(all_items)
    start = (page - 1) * page_size
    page_items = all_items[start : start + page_size]

    return JsonResponse({
        "total": total,
        "page": page,
        "pageSize": page_size,
        "totalPages": max(1, (total + page_size - 1) // page_size),
        "users": [
            {
                "id": str(u.pk),
                "username": u.username,
                "email": u.email,
                "firstName": u.first_name,
                "lastName": u.last_name,
                "fullName": f"{u.first_name} {u.last_name}".strip(),
                "studentId": u.student_id,
                "programmeId": u.academic_programme_id,
                "programmeCode": u.academic_programme.code if u.academic_programme else None,
                "programmeName": u.academic_programme.name if u.academic_programme else None,
                "joiningBatch": u.joining_batch,
                "expectedGraduationYear": u.expected_graduation_year,
                "accountType": _user_account_type(u),
                "isVerified": u.is_verified_contributor,
                "isAlumni": u.is_alumni_qualified,
                "isModerator": u.is_moderator,
                "isAdministrator": u.is_administrator,
                "isSuperuser": u.is_superuser,
                "isBanned": u.is_banned,
                "nameUpdatedAt": u.name_updated_at.isoformat() if u.name_updated_at else None,
                "canSelfEditName": u.name_updated_at is None,
            }
            for u in page_items
        ],
    })


@never_cache
@require_GET
def admin_user_detail(request, user_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    u = get_object_or_404(User.objects.select_related("academic_programme"), pk=user_id)
    logs = AdminAuditLog.objects.filter(target_type="User", target_id=str(u.pk)).order_by("-created_at")[:20]
    return JsonResponse({
        "user": {
            "id": str(u.pk),
            "username": u.username,
            "email": u.email,
            "firstName": u.first_name,
            "lastName": u.last_name,
            "fullName": f"{u.first_name} {u.last_name}".strip(),
            "studentId": u.student_id,
            "programmeId": u.academic_programme_id,
            "programmeCode": u.academic_programme.code if u.academic_programme else None,
            "programmeName": u.academic_programme.name if u.academic_programme else None,
            "joiningBatch": u.joining_batch,
            "expectedGraduationYear": u.expected_graduation_year,
            "graduationYearOverride": u.graduation_year_override,
            "accountType": _user_account_type(u),
            "isVerified": u.is_verified_contributor,
            "isAlumni": u.is_alumni_qualified,
            "isModerator": u.is_moderator,
            "isAdministrator": u.is_administrator,
            "isSuperuser": u.is_superuser,
            "isBanned": u.is_banned,
            "nameUpdatedAt": u.name_updated_at.isoformat() if u.name_updated_at else None,
            "canSelfEditName": u.name_updated_at is None,
            "dateJoined": u.date_joined.isoformat() if u.date_joined else None,
            "lastLogin": u.last_login.isoformat() if u.last_login else None,
            "contributions": {
                "experiences": InterviewExperience.objects.filter(author=u).count(),
                "reviews": CompanyReview.objects.filter(author=u).count(),
                "resources": PreparationResource.objects.filter(author=u).count(),
            },
        },
        "auditHistory": [
            {
                "id": l.id,
                "action": l.action,
                "details": l.details,
                "createdAt": l.created_at.isoformat(),
            }
            for l in logs
        ],
    })


@never_cache
@require_http_methods(["PATCH"])
@csrf_protect
def admin_update_user_academic(request, user_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    target = get_object_or_404(User, pk=user_id)
    if target.is_superuser and not admin_user.is_superuser:
        return JsonResponse({"error": "Cannot modify a Super Administrator"}, status=403)
    try:
        body = json.loads(request.body)
        reason = (body.get("reason") or "").strip()
        if not reason:
            return JsonResponse({"error": "Reason is required for academic corrections"}, status=400)
        if "programmeId" in body:
            prog = AcademicProgramme.objects.filter(pk=body["programmeId"]).first() if body["programmeId"] else None
            target.academic_programme = prog
            if prog and not target.academic_onboarding_completed_at:
                target.academic_onboarding_completed_at = timezone.now()
        if "graduationYearOverride" in body:
            val = body["graduationYearOverride"]
            target.graduation_year_override = int(val) if val else None
        target.save(update_fields=["academic_programme", "academic_onboarding_completed_at", "graduation_year_override"])
        AdminAuditLog.objects.create(
            actor=admin_user,
            action="ADMIN_ACADEMIC_CORRECTION",
            target_type="User",
            target_id=str(target.pk),
            details={"programmeId": target.academic_programme_id, "graduationYearOverride": target.graduation_year_override, "reason": reason},
        )
        return JsonResponse({"ok": True})
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@never_cache
@require_POST
@csrf_protect
def admin_toggle_ban_v2(request, user_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    target = get_object_or_404(User, pk=user_id)
    if target.pk == admin_user.pk:
        return JsonResponse({"error": "Cannot ban your own account"}, status=403)
    if target.is_superuser and not admin_user.is_superuser:
        return JsonResponse({"error": "Cannot modify a Super Administrator"}, status=403)
    body = json.loads(request.body or "{}")
    reason = (body.get("reason") or "").strip()
    if not reason:
        return JsonResponse({"error": "Reason is required for ban/unban"}, status=400)
    target.is_banned = not target.is_banned
    target.save(update_fields=["is_banned"])
    AdminAuditLog.objects.create(
        actor=admin_user,
        action="TOGGLE_USER_BAN",
        target_type="User",
        target_id=str(target.pk),
        details={"is_banned": target.is_banned, "reason": reason},
    )
    return JsonResponse({"id": str(target.pk), "isBanned": target.is_banned})


@never_cache
@require_POST
@csrf_protect
def admin_toggle_moderator(request, user_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    target = get_object_or_404(User, pk=user_id)
    target.is_moderator = not target.is_moderator
    target.save(update_fields=["is_moderator"])
    AdminAuditLog.objects.create(
        actor=admin_user,
        action="TOGGLE_MODERATOR_ROLE",
        target_type="User",
        target_id=str(target.pk),
        details={"is_moderator": target.is_moderator},
    )
    return JsonResponse({"id": str(target.pk), "isModerator": target.is_moderator})
