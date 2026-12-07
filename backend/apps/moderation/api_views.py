import json

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.common.enums import PublicationStatus
from apps.companies.api_views import _unique_company_slug
from apps.companies.models import Company, CompanyProposal
from apps.drives.models import CampusDrive
from apps.experiences.models import InterviewExperience
from apps.moderation.models import ContentReport, ContentRevision
from apps.resources.models import PreparationResource
from apps.reviews.models import CompanyReview
from apps.users.models import AdminAuditLog, AlumniQualificationDeclaration


def _require_auth(request):
    u = request.user
    if not u.is_authenticated or not u.is_active or u.is_banned:
        return None
    return u


def _require_staff(request):
    u = _require_auth(request)
    if not u or not (u.is_moderator or u.is_staff or u.is_administrator or u.is_superuser):
        return None
    return u


def _require_admin(request):
    u = _require_auth(request)
    if not u or not (u.is_administrator or u.is_superuser):
        return None
    return u


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def moderation_reports_collection(request):
    if request.method == "GET":
        if not _require_staff(request):
            return JsonResponse({"error": "Moderator privileges required"}, status=403)
        reports = ContentReport.objects.select_related("reporter").order_by("-created_at")[:50]
        return JsonResponse({
            "reports": [
                {
                    "id": str(r.id),
                    "targetContentType": r.content_type,
                    "targetObjectId": str(r.object_id),
                    "targetTitle": f"{r.content_type} #{r.object_id}",
                    "reporterPseudonym": r.reporter.username,
                    "severity": r.severity,
                    "reason": r.reason,
                    "details": r.details,
                    "status": r.report_status,
                    "createdAt": r.created_at.isoformat(),
                }
                for r in reports
            ]
        })

    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    try:
        body = json.loads(request.body)
        raw_ct = (body.get("contentType") or body.get("targetContentType") or "").strip().upper()
        ct_map = {
            "INTERVIEW_EXPERIENCE": "interviewexperience",
            "INTERVIEWEXPERIENCE": "interviewexperience",
            "COMPANY_REVIEW": "companyreview",
            "COMPANYREVIEW": "companyreview",
            "RESOURCE": "preparationresource",
            "PREPARATION_RESOURCE": "preparationresource",
            "PREPARATIONRESOURCE": "preparationresource",
            "CAMPUS_DRIVE": "campusdrive",
            "CAMPUSDRIVE": "campusdrive",
        }
        content_type = ct_map.get(raw_ct, raw_ct.lower())
        raw_obj_id = body.get("objectId") if body.get("objectId") is not None else body.get("targetObjectId")

        raw_reason = (body.get("reason") or "").strip().upper()
        reason_map = {
            "INACCURATE_INFORMATION": "INACCURATE",
            "HARASSMENT": "ABUSIVE",
            "LEGAL_OR_NDA_VIOLATION": "NDA_VIOLATION",
            "PRIVACY_VIOLATION": "ABUSIVE",
            "COPYRIGHT_INFRINGEMENT": "NDA_VIOLATION",
        }
        reason = reason_map.get(raw_reason, raw_reason or "OTHER")

        raw_severity = (body.get("severity") or "MEDIUM").strip().upper()
        severity = "MEDIUM" if raw_severity == "ORDINARY" else raw_severity

        report = ContentReport.objects.create(
            reporter=user,
            content_type=content_type,
            object_id=int(raw_obj_id),
            severity=severity,
            reason=reason,
            details=(body.get("details") or "").strip(),
        )
        return JsonResponse({"id": str(report.id), "status": report.report_status}, status=201)
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@never_cache
@require_POST
@csrf_protect
def moderation_resolve_report(request, report_id):
    user = _require_staff(request)
    if not user:
        return JsonResponse({"error": "Moderator privileges required"}, status=403)
    report = get_object_or_404(ContentReport, pk=report_id)
    if report.reporter_id == user.pk:
        return JsonResponse({"error": "Anti-self-approval: cannot resolve your own report"}, status=403)
    body = json.loads(request.body or "{}")
    action = body.get("action")
    if action not in ("SUPPRESS", "DISMISS"):
        return JsonResponse({"error": "Invalid action; expected SUPPRESS or DISMISS"}, status=400)
    if report.report_status != "PENDING":
        return JsonResponse({"error": "Report has already been resolved"}, status=400)
    with transaction.atomic():
        if action == "SUPPRESS":
            target_map = {
                "EXPERIENCE": InterviewExperience,
                "INTERVIEWEXPERIENCE": InterviewExperience,
                "INTERVIEW_EXPERIENCE": InterviewExperience,
                "REVIEW": CompanyReview,
                "COMPANYREVIEW": CompanyReview,
                "COMPANY_REVIEW": CompanyReview,
                "RESOURCE": PreparationResource,
                "PREPARATIONRESOURCE": PreparationResource,
                "PREPARATION_RESOURCE": PreparationResource,
                "DRIVE": CampusDrive,
                "CAMPUSDRIVE": CampusDrive,
                "CAMPUS_DRIVE": CampusDrive,
            }
            target_cls = target_map.get(report.content_type.upper())
            if target_cls:
                target_cls.objects.filter(pk=report.object_id).update(status=PublicationStatus.REMOVED)
            report.report_status = "ACTION_TAKEN"
        else:
            report.report_status = "REPORT_DISMISSED"
        report.save(update_fields=["report_status"])
    return JsonResponse({"ok": True, "status": report.report_status})


@never_cache
@require_GET
def moderation_revisions_collection(request):
    if not _require_staff(request):
        return JsonResponse({"error": "Moderator privileges required"}, status=403)
    revs = ContentRevision.objects.select_related("author").order_by("-created_at")[:50]
    return JsonResponse({
        "revisions": [
            {
                "id": str(rv.id),
                "contentType": rv.content_type,
                "objectId": str(rv.object_id),
                "authorPseudonym": rv.author.username,
                "status": rv.revision_status,
                "proposedChanges": rv.proposed_payload,
                "createdAt": rv.created_at.isoformat(),
            }
            for rv in revs
        ]
    })


@never_cache
@require_POST
@csrf_protect
def moderation_resolve_revision(request, revision_id):
    user = _require_staff(request)
    if not user:
        return JsonResponse({"error": "Moderator privileges required"}, status=403)
    rev = get_object_or_404(ContentRevision, pk=revision_id)
    if rev.author_id == user.pk:
        return JsonResponse({"error": "Anti-self-approval: cannot resolve your own revision"}, status=403)
    body = json.loads(request.body or "{}")
    action = body.get("action")
    if action not in ("MERGE", "DISCARD"):
        return JsonResponse({"error": "Invalid action; expected MERGE or DISCARD"}, status=400)
    if rev.revision_status != "PENDING_REVISION":
        return JsonResponse({"error": "Revision is no longer pending"}, status=400)
    with transaction.atomic():
        if action == "MERGE":
            target_map = {
                "EXPERIENCE": (InterviewExperience, {"overall_feedback", "preparation_advice", "candidate_outcome"}),
                "INTERVIEWEXPERIENCE": (InterviewExperience, {"overall_feedback", "preparation_advice", "candidate_outcome"}),
                "INTERVIEW_EXPERIENCE": (InterviewExperience, {"overall_feedback", "preparation_advice", "candidate_outcome"}),
                "REVIEW": (CompanyReview, {"pros", "cons", "overall_rating"}),
                "COMPANYREVIEW": (CompanyReview, {"pros", "cons", "overall_rating"}),
                "COMPANY_REVIEW": (CompanyReview, {"pros", "cons", "overall_rating"}),
                "RESOURCE": (PreparationResource, {"title", "url", "content", "tags"}),
                "PREPARATIONRESOURCE": (PreparationResource, {"title", "url", "content", "tags"}),
                "PREPARATION_RESOURCE": (PreparationResource, {"title", "url", "content", "tags"}),
            }
            entry = target_map.get(rev.content_type.upper())
            if not entry or not isinstance(rev.proposed_payload, dict):
                return JsonResponse({"error": "Invalid revision target or payload"}, status=400)
            target_cls, allowed_fields = entry
            target_obj = target_cls.objects.filter(pk=rev.object_id).first()
            if not target_obj:
                return JsonResponse({"error": "Revision target record not found"}, status=404)
            updated_fields = []
            for k, v in rev.proposed_payload.items():
                if k in allowed_fields:
                    if k == "overall_rating":
                        try:
                            rating_val = float(v)
                        except (TypeError, ValueError):
                            return JsonResponse({"error": "Invalid overall_rating value"}, status=400)
                        if not (1 <= rating_val <= 5):
                            return JsonResponse({"error": "overall_rating must be between 1 and 5"}, status=400)
                        v = rating_val
                    elif k in ("pros", "cons", "title", "content", "overall_feedback", "preparation_advice"):
                        if not isinstance(v, str) or not v.strip():
                            return JsonResponse({"error": f"Invalid or empty value for {k}"}, status=400)
                        v = v.strip()
                    setattr(target_obj, k, v)
                    updated_fields.append(k)
            if not updated_fields:
                return JsonResponse({"error": "No permitted fields to merge"}, status=400)
            target_obj.save(update_fields=updated_fields)
            rev.revision_status = "MERGED"
        else:
            rev.revision_status = "DISCARDED"
        rev.save(update_fields=["revision_status"])
    return JsonResponse({"ok": True, "status": rev.revision_status})


@never_cache
@require_GET
def admin_moderation_items(request):
    if not _require_admin(request):
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    exps = InterviewExperience.objects.filter(status=PublicationStatus.PENDING).select_related("author", "job_role__campus_drive__company")[:25]
    revs = CompanyReview.objects.filter(status=PublicationStatus.PENDING).select_related("author", "company")[:25]
    res_list = PreparationResource.objects.filter(status=PublicationStatus.PENDING).select_related("author")[:25]
    props = CompanyProposal.objects.filter(proposal_status="PENDING").select_related("author")[:25]
    alums = AlumniQualificationDeclaration.objects.filter(declaration_status="PENDING").select_related("user")[:25]
    return JsonResponse({
        "experiences": [{"id": str(e.id), "title": f"{e.job_role.campus_drive.company.name} — {e.job_role.title}", "author": e.author.username, "outcome": e.candidate_outcome} for e in exps],
        "reviews": [{"id": str(r.id), "title": f"{r.company.name} ({r.job_role_family})", "author": r.author.username, "rating": float(r.overall_rating) if r.overall_rating is not None else 0.0} for r in revs],
        "resources": [{"id": str(r.id), "title": r.title, "author": r.author.username, "topic": r.resource_type} for r in res_list],
        "proposals": [{"id": str(p.id), "name": p.name, "industry": p.industry, "proposer": p.author.username} for p in props],
        "alumni": [{"id": str(a.id), "user": a.user.username, "employer": a.employer_name, "year": a.graduation_year} for a in alums],
    })


@never_cache
@require_POST
@csrf_protect
def admin_moderate_item(request, item_type, item_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    body = json.loads(request.body or "{}")
    decision = body.get("decision", "APPROVED")
    if decision not in ("APPROVED", "REJECTED", "CHANGES_REQUESTED"):
        return JsonResponse({"error": "Invalid decision"}, status=400)

    model_map = {
        "experience": (InterviewExperience, "author_id", "status"),
        "review": (CompanyReview, "author_id", "status"),
        "resource": (PreparationResource, "author_id", "status"),
        "proposal": (CompanyProposal, "author_id", "proposal_status"),
        "alumni": (AlumniQualificationDeclaration, "user_id", "declaration_status"),
    }
    if item_type not in model_map:
        return JsonResponse({"error": "Invalid item type"}, status=400)

    model_cls, owner_field, status_field = model_map[item_type]
    obj = get_object_or_404(model_cls, pk=item_id)
    if getattr(obj, owner_field) == admin_user.pk:
        return JsonResponse({"error": "Anti-self-approval: cannot moderate your own record"}, status=403)

    with transaction.atomic():
        setattr(obj, status_field, decision)
        obj.save(update_fields=[status_field])
        if item_type == "alumni" and decision == "APPROVED":
            obj.user.is_alumni_qualified = True
            obj.user.save(update_fields=["is_alumni_qualified"])
        if item_type == "proposal" and decision == "APPROVED":
            if not Company.objects.filter(name__iexact=obj.name).exists():
                Company.objects.create(
                    name=obj.name,
                    slug=_unique_company_slug(obj.name),
                    industry=obj.industry,
                    website=obj.website,
                    is_verified=True,
                )
        AdminAuditLog.objects.create(
            actor=admin_user,
            action=f"MODERATE_{item_type.upper()}",
            target_type=model_cls.__name__,
            target_id=str(obj.pk),
            details={"decision": decision},
        )
    return JsonResponse({"ok": True, "status": decision})
