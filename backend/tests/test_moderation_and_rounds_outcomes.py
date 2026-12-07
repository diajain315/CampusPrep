import pytest
from django.test import Client

from apps.common.enums import PublicationStatus
from apps.companies.models import Company
from apps.drives.models import CampusDrive, JobRole, SelectionProcess, SelectionRound
from apps.experiences.models import InterviewExperience
from apps.moderation.models import ContentReport, ContentRevision
from apps.users.models import User


@pytest.mark.django_db
def test_revision_merge_applies_changes_and_report_suppression_hides_content():
    mod = User(username="mod_outcome", is_moderator=True, is_active=True)
    mod.set_password("StrongPass123!")
    super(User, mod).save()

    author = User.objects.create(email="202301444@dau.ac.in", google_sub="sub-444", is_verified_contributor=True)
    company = Company.objects.create(name="OutcomeCorp", slug="outcomecorp", industry="Tech")
    drive = CampusDrive.objects.create(company=company, recruitment_year=2027, status=PublicationStatus.APPROVED)
    role = JobRole.objects.create(campus_drive=drive, title="SDE", role_type="FULL_TIME")
    exp = InterviewExperience.objects.create(
        job_role=role,
        author=author,
        candidate_outcome="OFFERED",
        overall_feedback="Original approved text",
        status=PublicationStatus.APPROVED,
    )

    rev = ContentRevision.objects.create(
        author=author,
        content_type="interviewexperience",
        object_id=exp.id,
        proposed_payload={"overall_feedback": "Updated merged text"},
        revision_status="PENDING_REVISION",
    )

    # While pending, approved content remains unchanged
    exp.refresh_from_db()
    assert exp.overall_feedback == "Original approved text"

    c_mod = Client()
    c_mod.force_login(mod)

    # Merging applies proposed_changes to target record
    res_merge = c_mod.post(f"/api/v1/moderation/revisions/{rev.id}/resolve/", data='{"action":"MERGE"}', content_type="application/json")
    assert res_merge.status_code == 200
    exp.refresh_from_db()
    assert exp.overall_feedback == "Updated merged text"
    assert exp.status == PublicationStatus.APPROVED

    # Suppressing report hides target from public API
    reporter = User.objects.create(email="202301445@dau.ac.in", google_sub="sub-445")
    rep = ContentReport.objects.create(
        reporter=reporter,
        content_type="interviewexperience",
        object_id=exp.id,
        severity="HIGH",
        reason="INACCURATE_CONTENT",
    )
    res_sup = c_mod.post(f"/api/v1/moderation/reports/{rep.id}/resolve/", data='{"action":"SUPPRESS"}', content_type="application/json")
    assert res_sup.status_code == 200
    exp.refresh_from_db()
    assert exp.status == PublicationStatus.REMOVED
    pub_exps = Client().get("/api/v1/experiences/?companySlug=outcomecorp").json()["experiences"]
    assert len(pub_exps) == 0


@pytest.mark.django_db
def test_selection_round_persisted_ordering_after_reorder_and_delete():
    admin = User(username="rnd_admin", is_administrator=True, is_active=True)
    admin.set_password("StrongPass123!")
    super(User, admin).save()

    company = Company.objects.create(name="RoundCorp", slug="roundcorp", industry="Tech")
    drive = CampusDrive.objects.create(company=company, recruitment_year=2027)
    role = JobRole.objects.create(campus_drive=drive, title="SDE", role_type="FULL_TIME")
    sp = SelectionProcess.objects.create(job_role=role)

    c = Client()
    c.force_login(admin)
    r1 = c.post(f"/api/v1/admin/roles/{role.id}/rounds/", data='{"name":"OA","roundType":"ONLINE_ASSESSMENT"}', content_type="application/json").json()["id"]
    r2 = c.post(f"/api/v1/admin/roles/{role.id}/rounds/", data='{"name":"Tech 1","roundType":"TECHNICAL_INTERVIEW"}', content_type="application/json").json()["id"]
    r3 = c.post(f"/api/v1/admin/roles/{role.id}/rounds/", data='{"name":"HR","roundType":"HR_INTERVIEW"}', content_type="application/json").json()["id"]

    # Move r3 UP -> order becomes OA (1), HR (2), Tech 1 (3)
    assert c.patch(f"/api/v1/admin/rounds/{r3}/", data='{"direction":"UP"}', content_type="application/json").status_code == 200
    names = list(SelectionRound.objects.filter(selection_process=sp).order_by("round_number").values_list("name", flat=True))
    assert names == ["OA", "HR", "Tech 1"]

    # Delete r1 (OA) -> remaining rounds renumbered 1, 2
    assert c.delete(f"/api/v1/admin/rounds/{r1}/").status_code == 200
    nums = list(SelectionRound.objects.filter(selection_process=sp).order_by("round_number").values_list("round_number", flat=True))
    assert nums == [1, 2]


@pytest.mark.django_db
def test_round_reorder_rejects_invalid_direction():
    from apps.companies.models import Company
    from apps.drives.models import CampusDrive, JobRole, RecruitmentCycle, SelectionProcess, SelectionRound

    admin = User.objects.create_user(username="admin_dir", email="ad@dau.ac.in", password="pw", is_staff=True, is_superuser=True)
    comp = Company.objects.create(name="DirCo", slug="dirco")
    cycle, _ = RecruitmentCycle.objects.get_or_create(label="2027", defaults={"start_year": 2026, "end_year": 2027})
    drive = CampusDrive.objects.create(company=comp, recruitment_cycle=cycle, recruitment_year=2027, status="APPROVED")
    role = JobRole.objects.create(campus_drive=drive, title="SDE")
    sp = SelectionProcess.objects.create(job_role=role)
    r1 = SelectionRound.objects.create(selection_process=sp, round_number=1, name="OA", round_type="ONLINE_ASSESSMENT")

    c = Client()
    c.force_login(admin)
    resp = c.patch(f"/api/v1/admin/rounds/{r1.id}/", data='{"direction":"LEFT"}', content_type="application/json")
    assert resp.status_code == 400


@pytest.mark.django_db
def test_company_review_revision_validates_overall_rating():
    from apps.companies.models import Company
    from apps.moderation.models import ContentRevision
    from apps.reviews.models import CompanyReview

    author = User.objects.create_user(username="rev_auth", email="ra@dau.ac.in", password="pw")
    mod = User.objects.create_user(username="rev_mod", email="rm@dau.ac.in", password="pw", is_staff=True)
    comp = Company.objects.create(name="RevCo", slug="revco")
    rev = CompanyReview.objects.create(
        company=comp,
        author=author,
        job_role_family="SDE",
        tenure_band="0-1y",
        pros="Good",
        cons="None",
        work_life_rating=4,
        culture_rating=4,
        growth_rating=4,
        compensation_rating=4,
        status="APPROVED",
    )
    bad_revision = ContentRevision.objects.create(
        content_type="companyreview",
        object_id=rev.id,
        author=author,
        proposed_payload={"overall_rating": 6, "pros": "Great"},
        revision_status="PENDING_REVISION",
    )
    good_revision = ContentRevision.objects.create(
        content_type="companyreview",
        object_id=rev.id,
        author=author,
        proposed_payload={"overall_rating": 4.5, "pros": "Great culture"},
        revision_status="PENDING_REVISION",
    )

    c = Client()
    c.force_login(mod)
    bad_resp = c.post(f"/api/v1/moderation/revisions/{bad_revision.id}/resolve/", data='{"action":"MERGE"}', content_type="application/json")
    assert bad_resp.status_code == 400
    bad_revision.refresh_from_db()
    assert bad_revision.revision_status == "PENDING_REVISION"

    good_resp = c.post(f"/api/v1/moderation/revisions/{good_revision.id}/resolve/", data='{"action":"MERGE"}', content_type="application/json")
    assert good_resp.status_code == 200
    rev.refresh_from_db()
    assert rev.pros == "Great culture"
