import json

from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

from apps.common.api_views import _public_author, _require_auth
from apps.common.enums import PUBLIC_VISIBLE_STATUSES, PublicationStatus
from apps.drives.models import JobRole
from apps.experiences.eligibility import check_recruitment_contribution_eligibility
from apps.experiences.models import InterviewExperience


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def experiences_collection(request):
    if request.method == "GET":
        qs = InterviewExperience.objects.filter(status__in=PUBLIC_VISIBLE_STATUSES).select_related(
            "author", "job_role__campus_drive__company"
        ).prefetch_related("round_details__selection_round")
        company_slug = request.GET.get("companySlug")
        if company_slug and company_slug != "ALL":
            qs = qs.filter(job_role__campus_drive__company__slug=company_slug)
        outcome = (request.GET.get("candidateOutcome") or "").strip()
        if outcome and outcome != "ALL":
            qs = qs.filter(candidate_outcome=outcome)
        raw_year = (request.GET.get("recruitmentYear") or "").strip()
        if raw_year and raw_year != "ALL":
            try:
                qs = qs.filter(job_role__campus_drive__recruitment_year=int(raw_year))
            except ValueError:
                pass
        search_q = (request.GET.get("searchQuery") or request.GET.get("search") or "").strip()
        if search_q:
            qs = qs.filter(
                Q(overall_feedback__icontains=search_q)
                | Q(preparation_advice__icontains=search_q)
                | Q(job_role__title__icontains=search_q)
                | Q(job_role__campus_drive__company__name__icontains=search_q)
                | Q(round_details__questions_asked__icontains=search_q)
                | Q(round_details__topics_covered__icontains=search_q)
            ).distinct()
        return JsonResponse({
            "experiences": [
                {
                    "id": str(e.id),
                    "companyName": e.job_role.campus_drive.company.name,
                    "companySlug": e.job_role.campus_drive.company.slug,
                    "jobRoleTitle": e.job_role.title,
                    "recruitmentYear": e.job_role.campus_drive.recruitment_year,
                    "candidateOutcome": e.candidate_outcome,
                    "overallFeedback": e.overall_feedback,
                    "overallExperience": e.overall_feedback,
                    "preparationAdvice": e.preparation_advice,
                    "preparationTips": e.preparation_advice,
                    "roundDetails": [
                        {
                            "id": str(rd.id),
                            "roundNumber": rd.selection_round.round_number,
                            "roundName": rd.selection_round.name,
                            "roundType": rd.selection_round.round_type,
                            "questionsAsked": rd.questions_asked,
                            "topicsCovered": [t.strip() for t in rd.topics_covered.split(",") if t.strip()],
                            "candidateApproach": rd.candidate_approach,
                            "tips": rd.tips,
                        }
                        for rd in e.round_details.all()
                    ],
                    "author": _public_author(e.author, reveal_identity=e.reveal_identity),
                }
                for e in qs[:50]
            ]
        })

    user = _require_auth(request)
    if not user:
        return JsonResponse({"error": "Authentication required"}, status=401)
    try:
        body = json.loads(request.body)
        job_role = get_object_or_404(JobRole, pk=body.get("jobRoleId"))
        participation_raw = body.get("participationConfirmed", False) if isinstance(body, dict) else False
        if type(participation_raw) is not bool:
            return JsonResponse({"error": "participationConfirmed must be a boolean."}, status=400)
        participation_confirmed = participation_raw
    except (json.JSONDecodeError, TypeError, ValueError):
        return JsonResponse({"error": "Invalid payload"}, status=400)

    eligible, reason = check_recruitment_contribution_eligibility(
        user, job_role, participation_confirmed=participation_confirmed
    )
    if not eligible:
        return JsonResponse({"error": reason}, status=403)

    exp = InterviewExperience.objects.create(
        job_role=job_role,
        author=user,
        candidate_outcome=body.get("candidateOutcome", "OFFERED"),
        overall_feedback=(body.get("overallFeedback") or "").strip(),
        preparation_advice=(body.get("preparationAdvice") or "").strip(),
        participation_confirmed=True,
        status=PublicationStatus.PENDING,
    )
    return JsonResponse({"id": str(exp.id), "status": exp.status}, status=201)
