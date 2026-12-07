import json

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods

from apps.common.api_views import _public_author, _require_admin, _require_auth
from apps.common.enums import PUBLIC_VISIBLE_STATUSES, ProposalStatus
from apps.companies.models import Company, CompanyProposal
from apps.drives.models import CampusDrive
from apps.experiences.models import InterviewExperience
from apps.resources.models import PreparationResource
from apps.reviews.models import CompanyReview
from apps.users.models import AdminAuditLog


@never_cache
@require_GET
def list_companies(request):
    q = (request.GET.get("search") or "").strip()
    industry = (request.GET.get("industry") or "").strip()
    qs = Company.objects.annotate(
        drives_count=Count("campus_drives", filter=Q(campus_drives__status__in=PUBLIC_VISIBLE_STATUSES), distinct=True),
        avg_rating=Avg("company_reviews__overall_rating", filter=Q(company_reviews__status__in=PUBLIC_VISIBLE_STATUSES)),
    )
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(industry__icontains=q) | Q(overview__icontains=q))
    if industry and industry != "ALL":
        qs = qs.filter(industry=industry)
    return JsonResponse({
        "companies": [
            {
                "id": str(c.id),
                "name": c.name,
                "slug": c.slug,
                "industry": c.industry,
                "overview": c.overview,
                "websiteUrl": c.website,
                "logoUrl": c.logo_url,
                "headquarters": c.headquarters,
                "totalHistoricalDrives": c.drives_count,
                "averageInterviewDifficulty": "MEDIUM",
                "alumniOverallRating": round(float(c.avg_rating), 2) if c.avg_rating else None,
            }
            for c in qs.order_by("name")
        ]
    })


@never_cache
@require_GET
def company_detail(request, slug):
    c = get_object_or_404(Company, slug=slug)
    drives = CampusDrive.objects.filter(company=c, status__in=PUBLIC_VISIBLE_STATUSES).prefetch_related(
        "job_roles__eligible_programmes",
        "job_roles__selection_process__selection_rounds",
    ).order_by("-recruitment_year", "drive_title")

    exps = InterviewExperience.objects.filter(
        status__in=PUBLIC_VISIBLE_STATUSES,
        job_role__campus_drive__company=c,
    ).select_related("author", "job_role__campus_drive").prefetch_related("round_details__selection_round")

    reviews = CompanyReview.objects.filter(company=c, status__in=PUBLIC_VISIBLE_STATUSES).select_related("author")
    resources = PreparationResource.objects.filter(
        status__in=PUBLIC_VISIBLE_STATUSES
    ).filter(Q(title__icontains=c.name) | Q(tags__icontains=c.name)).select_related("author")

    return JsonResponse({
        "company": {
            "id": str(c.id),
            "name": c.name,
            "slug": c.slug,
            "industry": c.industry,
            "overview": c.overview,
            "websiteUrl": c.website,
            "logoUrl": c.logo_url,
            "headquarters": c.headquarters,
            "totalHistoricalDrives": drives.count(),
        },
        "drives": [
            {
                "id": str(d.id),
                "recruitmentYear": d.recruitment_year,
                "driveTitle": d.drive_title,
                "lifecycleStatus": d.lifecycle_status,
                "eligibilitySummary": d.eligibility_summary,
                "jobRoles": [
                    {
                        "id": str(jr.id),
                        "title": jr.title,
                        "roleType": jr.role_type,
                        "totalCtc": str(jr.total_ctc) if jr.total_ctc is not None else None,
                        "baseSalary": str(jr.base_salary) if jr.base_salary is not None else None,
                        "monthlyStipend": str(jr.monthly_stipend) if jr.monthly_stipend is not None else None,
                        "jobLocation": jr.job_location,
                        "currency": jr.currency,
                        "eligibleProgrammes": [{"id": p.id, "code": p.code, "name": p.name} for p in jr.eligible_programmes.all()],
                        "eligibleGraduationYears": jr.eligible_graduation_years,
                        "selectionRounds": [
                            {
                                "id": str(r.id),
                                "roundNumber": r.round_number,
                                "roundType": r.round_type,
                                "title": r.name,
                                "roundName": r.name,
                                "difficulty": r.difficulty,
                                "description": r.description,
                            }
                            for r in jr.selection_process.selection_rounds.all().order_by("round_number")
                        ] if hasattr(jr, "selection_process") else [],
                    }
                    for jr in d.job_roles.all()
                ],
            }
            for d in drives
        ],
        "experiences": [
            {
                "id": str(e.id),
                "jobRoleId": str(e.job_role_id),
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
            for e in exps
        ],
        "reviews": [
            {
                "id": str(rev.id),
                "ratingOverall": float(rev.overall_rating) if rev.overall_rating is not None else 0.0,
                "ratingWlb": rev.work_life_rating,
                "ratingCulture": rev.culture_rating,
                "ratingGrowth": rev.growth_rating,
                "ratingCompensation": rev.compensation_rating,
                "jobRoleFamily": rev.job_role_family,
                "tenureBand": rev.tenure_band,
                "pros": rev.pros,
                "cons": rev.cons,
                "author": _public_author(rev.author, reveal_identity=rev.reveal_identity),
            }
            for rev in reviews
        ],
        "resources": [
            {
                "id": str(r.id),
                "title": r.title,
                "url": r.url,
                "topic": r.resource_type,
                "description": r.content,
                "author": _public_author(r.author, reveal_identity=r.reveal_identity),
            }
            for r in resources
        ],
    })


def _unique_company_slug(name, raw_slug="", exclude_pk=None):
    base_slug = slugify(raw_slug or name) or "company"
    slug = base_slug
    counter = 2
    while True:
        qs = Company.objects.filter(slug=slug)
        if exclude_pk is not None:
            qs = qs.exclude(pk=exclude_pk)
        if not qs.exists():
            return slug
        slug = f"{base_slug}-{counter}"
        counter += 1


def _validate_company_payload(body, *, instance=None):
    errors = {}
    name = (body.get("name") or "").strip() if isinstance(body, dict) else ""
    industry = (body.get("industry") or "").strip() if isinstance(body, dict) else ""
    website = (body.get("website") or body.get("websiteUrl") or "").strip() if isinstance(body, dict) else ""
    logo_url = (body.get("logoUrl") or body.get("logo_url") or "").strip() if isinstance(body, dict) else ""
    headquarters = (body.get("headquarters") or "").strip() if isinstance(body, dict) else ""
    overview = (body.get("overview") or "").strip() if isinstance(body, dict) else ""
    is_verified = bool(body.get("isVerified", True)) if isinstance(body, dict) else True

    if not name:
        errors["name"] = "Company name is required."
    else:
        dup_qs = Company.objects.filter(name__iexact=name)
        if instance:
            dup_qs = dup_qs.exclude(pk=instance.pk)
        if dup_qs.exists():
            errors["name"] = "A company with this name already exists."

    if not industry:
        errors["industry"] = "Industry is required."

    url_validator = URLValidator()
    if website:
        try:
            url_validator(website)
        except DjangoValidationError:
            errors["website"] = "Enter a valid URL (e.g. https://example.com)."
    if logo_url:
        try:
            url_validator(logo_url)
        except DjangoValidationError:
            errors["logoUrl"] = "Enter a valid logo URL."

    raw_slug = (body.get("slug") or "").strip().lower() if isinstance(body, dict) else ""
    slug = _unique_company_slug(name, raw_slug=raw_slug, exclude_pk=instance.pk if instance else None)

    return errors, {
        "name": name,
        "slug": slug,
        "industry": industry,
        "website": website,
        "logo_url": logo_url,
        "headquarters": headquarters,
        "overview": overview,
        "is_verified": is_verified,
    }


def _serialize_admin_company(c):
    return {
        "id": str(c.id),
        "name": c.name,
        "slug": c.slug,
        "industry": c.industry,
        "website": c.website,
        "logoUrl": c.logo_url,
        "headquarters": c.headquarters,
        "overview": c.overview,
        "isVerified": c.is_verified,
        "drivesCount": getattr(c, "drives_count", c.campus_drives.count()),
        "createdAt": c.created_at.isoformat() if c.created_at else None,
    }


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def admin_companies_collection(request):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)

    if request.method == "GET":
        qs = Company.objects.annotate(drives_count=Count("campus_drives", distinct=True)).order_by("name")
        q = (request.GET.get("q") or "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(industry__icontains=q) | Q(headquarters__icontains=q))
        industry = (request.GET.get("industry") or "").strip()
        if industry and industry != "ALL":
            qs = qs.filter(industry=industry)
        verified = (request.GET.get("verified") or "").strip()
        if verified == "VERIFIED":
            qs = qs.filter(is_verified=True)
        elif verified == "UNVERIFIED":
            qs = qs.filter(is_verified=False)

        all_items = list(qs)
        page = max(1, int(request.GET.get("page", 1)))
        page_size = min(50, max(1, int(request.GET.get("pageSize", 15))))
        total = len(all_items)
        start = (page - 1) * page_size
        return JsonResponse({
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": max(1, (total + page_size - 1) // page_size),
            "companies": [_serialize_admin_company(c) for c in all_items[start : start + page_size]],
        })

    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    errors, cleaned = _validate_company_payload(body)
    if errors:
        return JsonResponse({"error": "Validation failed.", "errors": errors}, status=400)

    comp = Company.objects.create(**cleaned)
    AdminAuditLog.objects.create(
        actor=admin_user,
        action="CREATE_COMPANY",
        target_type="Company",
        target_id=str(comp.pk),
        details={"name": comp.name, "slug": comp.slug},
    )
    return JsonResponse({"company": _serialize_admin_company(comp)}, status=201)


@never_cache
@require_http_methods(["GET", "PATCH", "DELETE"])
@csrf_protect
def admin_company_detail(request, company_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)

    comp = get_object_or_404(Company, pk=company_id)
    if request.method == "GET":
        drives = comp.campus_drives.order_by("-recruitment_year")
        return JsonResponse({
            "company": _serialize_admin_company(comp),
            "drives": [
                {"id": str(d.id), "recruitmentYear": d.recruitment_year, "driveTitle": d.drive_title, "lifecycleStatus": d.lifecycle_status}
                for d in drives
            ],
        })

    if request.method == "DELETE":
        if comp.campus_drives.exists():
            return JsonResponse({"error": "Cannot delete company with existing Campus Drives."}, status=409)
        name = comp.name
        comp.delete()
        AdminAuditLog.objects.create(
            actor=admin_user,
            action="DELETE_COMPANY",
            target_type="Company",
            target_id=str(company_id),
            details={"name": name},
        )
        return JsonResponse({"deleted": True})

    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    errors, cleaned = _validate_company_payload(body, instance=comp)
    if errors:
        return JsonResponse({"error": "Validation failed.", "errors": errors}, status=400)

    for k, v in cleaned.items():
        setattr(comp, k, v)
    comp.save()
    AdminAuditLog.objects.create(
        actor=admin_user,
        action="UPDATE_COMPANY",
        target_type="Company",
        target_id=str(comp.pk),
        details={"name": comp.name, "slug": comp.slug},
    )
    return JsonResponse({"company": _serialize_admin_company(comp)})


@never_cache
@require_http_methods(["POST"])
@csrf_protect
def propose_company(request):
    """Submit a new Company Proposal from a verified @dau.ac.in contributor."""
    user = _require_auth(request)
    if not user:
        return JsonResponse(
            {"error": "Sign in with your verified @dau.ac.in account to propose a company."},
            status=401,
        )
    if not user.is_verified_contributor:
        if user.is_administrator or user.is_superuser:
            return JsonResponse(
                {
                    "error": "You are currently signed in as Admin in this browser session. Sign in again with your @dau.ac.in account (or use an incognito window) to propose a company, or add companies directly in the Admin Portal."
                },
                status=403,
            )
        return JsonResponse(
            {"error": "Institutional @dau.ac.in verification is required to propose a company."},
            status=403,
        )

    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    if not isinstance(body, dict):
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    name = (body.get("name") or "").strip()
    industry = (body.get("industry") or "").strip()
    website = (body.get("website") or body.get("websiteUrl") or "").strip()
    justification = (body.get("justification") or "").strip()

    errors = {}
    if not name:
        errors["name"] = "Company name is required."
    elif len(name) > 255:
        errors["name"] = "Company name must be 255 characters or fewer."
    elif Company.objects.filter(name__iexact=name).exists():
        errors["name"] = "This company is already listed in the directory."
    elif CompanyProposal.objects.filter(name__iexact=name, proposal_status=ProposalStatus.PENDING).exists():
        errors["name"] = "A proposal for this company is already pending review."

    if not industry:
        errors["industry"] = "Industry is required."
    elif len(industry) > 150:
        errors["industry"] = "Industry must be 150 characters or fewer."

    if website:
        if len(website) > 300:
            errors["website"] = "Website URL must be 300 characters or fewer."
        else:
            try:
                URLValidator()(website)
            except DjangoValidationError:
                errors["website"] = "Enter a valid URL (e.g. https://example.com)."

    if errors:
        first_error = next(iter(errors.values()))
        return JsonResponse({"error": first_error, "errors": errors}, status=400)

    if not justification:
        justification = f"Proposed by verified contributor for upcoming campus recruitment ({industry})."

    proposal = CompanyProposal.objects.create(
        author=user,
        name=name,
        industry=industry,
        website=website,
        justification=justification,
        proposal_status=ProposalStatus.PENDING,
    )
    return JsonResponse(
        {
            "id": str(proposal.id),
            "name": proposal.name,
            "industry": proposal.industry,
            "website": proposal.website,
            "proposalStatus": proposal.proposal_status,
        },
        status=201,
    )
