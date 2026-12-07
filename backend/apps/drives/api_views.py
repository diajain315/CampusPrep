import json

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from apps.common.api_views import _require_admin
from apps.common.enums import PublicationStatus
from apps.companies.models import Company
from apps.drives.models import CampusDrive, JobRole, RecruitmentCycle, SelectionProcess, SelectionRound
from apps.experiences.models import InterviewExperience, RoundInterviewDetail
from apps.universities.models import AcademicProgramme
from apps.users.models import AdminAuditLog


@never_cache
@require_GET
def list_cycles(request):
    qs = RecruitmentCycle.objects.all().order_by("-end_year", "-start_year")
    return JsonResponse({
        "cycles": [
            {
                "id": c.id,
                "startYear": c.start_year,
                "endYear": c.end_year,
                "label": c.label,
                "isCurrent": c.is_current,
                "lifecycleStatus": c.lifecycle_status,
            }
            for c in qs
        ]
    })


@never_cache
@require_POST
@csrf_protect
def admin_create_cycle(request):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    try:
        body = json.loads(request.body)
        with transaction.atomic():
            is_current = bool(body.get("isCurrent", False))
            if is_current:
                RecruitmentCycle.objects.filter(is_current=True).update(is_current=False)
            cycle = RecruitmentCycle.objects.create(
                start_year=int(body["startYear"]),
                end_year=int(body["endYear"]),
                label=body["label"].strip(),
                is_current=is_current,
                lifecycle_status=body.get("lifecycleStatus", "UPCOMING"),
            )
            AdminAuditLog.objects.create(
                actor=admin_user,
                action="CREATE_RECRUITMENT_CYCLE",
                target_type="RecruitmentCycle",
                target_id=str(cycle.pk),
                details={"label": cycle.label, "is_current": cycle.is_current},
            )
        return JsonResponse({"id": cycle.id, "label": cycle.label}, status=201)
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@never_cache
@require_POST
@csrf_protect
def admin_set_current_cycle(request, cycle_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    cycle = get_object_or_404(RecruitmentCycle, pk=cycle_id)
    with transaction.atomic():
        RecruitmentCycle.objects.filter(is_current=True).update(is_current=False)
        cycle.is_current = True
        cycle.save(update_fields=["is_current"])
        AdminAuditLog.objects.create(
            actor=admin_user,
            action="SET_CURRENT_CYCLE",
            target_type="RecruitmentCycle",
            target_id=str(cycle.pk),
            details={"label": cycle.label},
        )
    return JsonResponse({"ok": True, "currentCycleId": cycle.id})


def _serialize_admin_drive(d):
    roles = d.job_roles.prefetch_related("eligible_programmes", "selection_process__selection_rounds").all()
    return {
        "id": str(d.id),
        "companyId": str(d.company_id),
        "companyName": d.company.name,
        "companyLogoUrl": d.company.logo_url,
        "recruitmentCycleId": d.recruitment_cycle_id,
        "recruitmentYear": d.recruitment_year,
        "driveTitle": d.drive_title,
        "lifecycleStatus": d.lifecycle_status,
        "status": d.status,
        "eligibilitySummary": d.eligibility_summary,
        "jobRoles": [
            {
                "id": str(jr.id),
                "title": jr.title,
                "roleType": jr.role_type,
                "totalCtc": str(jr.total_ctc) if jr.total_ctc is not None else "",
                "baseSalary": str(jr.base_salary) if jr.base_salary is not None else "",
                "monthlyStipend": str(jr.monthly_stipend) if jr.monthly_stipend is not None else "",
                "currency": jr.currency,
                "jobLocation": jr.job_location,
                "eligibleProgrammeIds": list(jr.eligible_programmes.values_list("id", flat=True)),
                "eligibleProgrammeCodes": list(jr.eligible_programmes.values_list("code", flat=True)),
                "eligibleGraduationYears": jr.eligible_graduation_years or [],
                "rounds": [
                    {
                        "id": str(r.id),
                        "roundNumber": r.round_number,
                        "name": r.name,
                        "roundType": r.round_type,
                        "difficulty": r.difficulty,
                        "durationMinutes": r.duration_minutes,
                        "description": r.description,
                    }
                    for r in jr.selection_process.selection_rounds.all().order_by("round_number")
                ]
                if hasattr(jr, "selection_process")
                else [],
            }
            for jr in roles
        ],
    }


@never_cache
@require_http_methods(["GET", "POST"])
@csrf_protect
def admin_drives_collection(request):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    if request.method == "GET":
        drives = CampusDrive.objects.select_related("company", "recruitment_cycle").prefetch_related(
            "job_roles__eligible_programmes", "job_roles__selection_process__selection_rounds"
        ).order_by("-recruitment_year", "company__name")[:100]
        return JsonResponse({
            "drives": [
                {
                    "id": str(d.id),
                    "companyId": str(d.company_id),
                    "companyName": d.company.name,
                    "recruitmentYear": d.recruitment_year,
                    "driveTitle": d.drive_title,
                    "lifecycleStatus": d.lifecycle_status,
                    "status": d.status,
                    "eligibilitySummary": d.eligibility_summary,
                    "jobRoles": [
                        {
                            "id": str(jr.id),
                            "title": jr.title,
                            "roleType": jr.role_type,
                            "totalCtc": str(jr.total_ctc) if jr.total_ctc is not None else None,
                            "monthlyStipend": str(jr.monthly_stipend) if jr.monthly_stipend is not None else None,
                            "jobLocation": jr.job_location,
                            "eligibleProgrammeCodes": list(jr.eligible_programmes.values_list("code", flat=True)),
                            "eligibleGraduationYears": jr.eligible_graduation_years,
                            "roundsCount": jr.selection_process.selection_rounds.count() if hasattr(jr, "selection_process") else 0,
                        }
                        for jr in d.job_roles.all()
                    ],
                }
                for d in drives
            ]
        })

    try:
        body = json.loads(request.body)
        company = get_object_or_404(Company, pk=body["companyId"])
        cycle = RecruitmentCycle.objects.filter(pk=body.get("recruitmentCycleId")).first() if body.get("recruitmentCycleId") else None
        drive = CampusDrive.objects.create(
            company=company,
            recruitment_cycle=cycle,
            recruitment_year=cycle.end_year if cycle else int(body["recruitmentYear"]),
            drive_title=(body.get("driveTitle") or "").strip(),
            lifecycle_status=body.get("lifecycleStatus", "UPCOMING"),
            eligibility_summary=(body.get("eligibilitySummary") or "").strip(),
            author=admin_user,
            status=PublicationStatus.APPROVED,
        )
        AdminAuditLog.objects.create(
            actor=admin_user,
            action="CREATE_CAMPUS_DRIVE",
            target_type="CampusDrive",
            target_id=str(drive.pk),
            details={"company": company.name, "year": drive.recruitment_year},
        )
        return JsonResponse({"id": str(drive.id)}, status=201)
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@never_cache
@require_http_methods(["GET", "PATCH", "DELETE"])
@csrf_protect
def admin_drive_detail(request, drive_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    drive = get_object_or_404(CampusDrive.objects.select_related("company", "recruitment_cycle"), pk=drive_id)

    if request.method == "GET":
        return JsonResponse({"drive": _serialize_admin_drive(drive)})

    if request.method == "DELETE":
        if InterviewExperience.objects.filter(job_role__campus_drive=drive).exists():
            return JsonResponse({"error": "Cannot delete drive with existing Interview Experiences."}, status=409)
        drive.delete()
        AdminAuditLog.objects.create(
            actor=admin_user,
            action="DELETE_CAMPUS_DRIVE",
            target_type="CampusDrive",
            target_id=str(drive_id),
            details={"company": drive.company.name, "year": drive.recruitment_year},
        )
        return JsonResponse({"deleted": True})

    body = json.loads(request.body or "{}")
    if "driveTitle" in body:
        drive.drive_title = (body["driveTitle"] or "").strip()
    if "lifecycleStatus" in body:
        drive.lifecycle_status = body["lifecycleStatus"]
    if "eligibilitySummary" in body:
        drive.eligibility_summary = (body["eligibilitySummary"] or "").strip()
    if "status" in body:
        new_status = body["status"]
        if new_status == PublicationStatus.APPROVED:
            roles = list(drive.job_roles.prefetch_related("eligible_programmes", "selection_process__selection_rounds"))
            if not roles:
                return JsonResponse({"error": "Add at least one Job Role before publishing."}, status=400)
            for jr in roles:
                if jr.eligible_programmes.count() == 0:
                    return JsonResponse({"error": f"Job Role '{jr.title}' must have eligible programmes configured before publishing."}, status=400)
                if jr.role_type != "FULL_TIME" and not (jr.eligible_graduation_years or []):
                    return JsonResponse({"error": f"Job Role '{jr.title}' must have eligible graduation years configured before publishing."}, status=400)
                rounds = list(jr.selection_process.selection_rounds.order_by("round_number")) if hasattr(jr, "selection_process") else []
                if not rounds or [r.round_number for r in rounds] != list(range(1, len(rounds) + 1)):
                    return JsonResponse({"error": f"Job Role '{jr.title}' must have a contiguous 1..N Selection Process before publishing."}, status=400)
        drive.status = new_status
    drive.save()
    AdminAuditLog.objects.create(
        actor=admin_user,
        action="UPDATE_CAMPUS_DRIVE",
        target_type="CampusDrive",
        target_id=str(drive.pk),
        details={"status": drive.status, "lifecycle_status": drive.lifecycle_status},
    )
    return JsonResponse({"drive": _serialize_admin_drive(drive)})


@never_cache
@require_POST
@csrf_protect
def admin_create_job_role(request, drive_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    drive = get_object_or_404(CampusDrive, pk=drive_id)
    try:
        body = json.loads(request.body)
        with transaction.atomic():
            role = JobRole.objects.create(
                campus_drive=drive,
                title=body["title"].strip(),
                role_type=body.get("roleType", "FULL_TIME"),
                total_ctc=body.get("totalCtc") or None,
                base_salary=body.get("baseSalary") or None,
                monthly_stipend=body.get("monthlyStipend") or None,
                job_location=(body.get("jobLocation") or "").strip(),
                eligible_graduation_years=body.get("eligibleGraduationYears") or [],
            )
            prog_ids = body.get("eligibleProgrammeIds") or []
            if prog_ids:
                role.eligible_programmes.set(AcademicProgramme.objects.filter(id__in=prog_ids))
            SelectionProcess.objects.create(job_role=role)
            AdminAuditLog.objects.create(
                actor=admin_user,
                action="CREATE_JOB_ROLE",
                target_type="JobRole",
                target_id=str(role.pk),
                details={"title": role.title, "drive_id": str(drive.pk)},
            )
        return JsonResponse({"id": str(role.id), "title": role.title}, status=201)
    except Exception as exc:
        return JsonResponse({"error": str(exc)}, status=400)


@never_cache
@require_http_methods(["PATCH", "DELETE"])
@csrf_protect
def admin_role_detail(request, role_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    role = get_object_or_404(JobRole, pk=role_id)

    if request.method == "DELETE":
        if role.interview_experiences.exists():
            return JsonResponse({"error": "Cannot delete Job Role with existing Interview Experiences."}, status=409)
        role.delete()
        return JsonResponse({"deleted": True})

    body = json.loads(request.body or "{}")
    with transaction.atomic():
        if "title" in body:
            role.title = (body["title"] or "").strip()
        if "roleType" in body:
            role.role_type = body["roleType"]
        if "totalCtc" in body:
            role.total_ctc = body["totalCtc"] or None
        if "baseSalary" in body:
            role.base_salary = body["baseSalary"] or None
        if "monthlyStipend" in body:
            role.monthly_stipend = body["monthlyStipend"] or None
        if "jobLocation" in body:
            role.job_location = (body["jobLocation"] or "").strip()
        if "currency" in body:
            role.currency = (body["currency"] or "INR").strip()
        if "eligibleGraduationYears" in body:
            role.eligible_graduation_years = [int(y) for y in (body["eligibleGraduationYears"] or [])]
        role.save()
        if "eligibleProgrammeIds" in body:
            role.eligible_programmes.set(AcademicProgramme.objects.filter(id__in=body["eligibleProgrammeIds"] or []))
    return JsonResponse({"ok": True})


@never_cache
@require_POST
@csrf_protect
def admin_create_round(request, role_id):
    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    role = get_object_or_404(JobRole, pk=role_id)
    body = json.loads(request.body or "{}")
    name = (body.get("name") or "").strip()
    if not name:
        return JsonResponse({"error": "Round name is required."}, status=400)

    from apps.drives.services import DriveService

    with transaction.atomic():
        sp, _ = SelectionProcess.objects.get_or_create(job_role=role)
        next_num = sp.selection_rounds.count() + 1
        rnd = DriveService.add_selection_round(
            process=sp,
            round_number=next_num,
            name=name,
            round_type=body.get("roundType", "TECHNICAL_INTERVIEW"),
            difficulty=body.get("difficulty", "MEDIUM"),
            description=(body.get("description") or "").strip(),
            duration_minutes=int(body["durationMinutes"]) if body.get("durationMinutes") else None,
        )
    return JsonResponse({"id": str(rnd.id), "roundNumber": rnd.round_number}, status=201)


@never_cache
@require_http_methods(["PATCH", "DELETE"])
@csrf_protect
def admin_round_detail(request, round_id):
    from apps.drives.services import DriveService

    admin_user = _require_admin(request)
    if not admin_user:
        return JsonResponse({"error": "Administrator privileges required"}, status=403)
    rnd = get_object_or_404(SelectionRound, pk=round_id)
    sp = rnd.selection_process

    if request.method == "DELETE":
        if RoundInterviewDetail.objects.filter(selection_round=rnd).exists():
            return JsonResponse({"error": "Cannot delete round referenced by Interview Experiences."}, status=409)
        DriveService.delete_selection_round(rnd)
        return JsonResponse({"deleted": True})

    body = json.loads(request.body or "{}")
    if "direction" in body and body["direction"] not in ("UP", "DOWN"):
        return JsonResponse({"error": "Invalid direction; expected UP or DOWN"}, status=400)

    with transaction.atomic():
        SelectionProcess.objects.select_for_update().get(pk=sp.pk)
        if "direction" in body:
            ordered_ids = list(sp.selection_rounds.order_by("round_number").values_list("id", flat=True))
            if rnd.id in ordered_ids:
                idx = ordered_ids.index(rnd.id)
                swap_idx = idx - 1 if body["direction"] == "UP" else idx + 1
                if 0 <= swap_idx < len(ordered_ids):
                    ordered_ids[idx], ordered_ids[swap_idx] = ordered_ids[swap_idx], ordered_ids[idx]
                    DriveService.reorder_selection_rounds(sp, ordered_ids)
                    rnd.refresh_from_db()
        if "name" in body:
            rnd.name = (body["name"] or "").strip()
        if "roundType" in body:
            rnd.round_type = body["roundType"]
        if "difficulty" in body:
            rnd.difficulty = body["difficulty"]
        if "durationMinutes" in body:
            rnd.duration_minutes = int(body["durationMinutes"]) if body["durationMinutes"] else None
        if "description" in body:
            rnd.description = (body["description"] or "").strip()
        rnd.save()
    return JsonResponse({"ok": True})
