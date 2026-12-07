import pytest
from django.core.exceptions import PermissionDenied
from apps.users.models import User, AlumniQualificationDeclaration
from apps.users.permissions import IsVerifiedContributor, IsAlumniContributor
from apps.drives.models import JobRole, SelectionProcess
from apps.companies.models import Company
from apps.drives.models import CampusDrive
from apps.experiences.models import InterviewExperience
from apps.common.enums import CandidateOutcome, PublicationStatus
from apps.moderation.services import ModerationService


@pytest.mark.django_db
class TestBusinessRule1InstitutionalVerificationBarrier:
    """
    IT643 Canonical Business Rule 1:
    An unverified user cannot author or submit an Interview Experience,
    Campus Drive, or Company Review.
    """

    @pytest.fixture
    def setup_entities(self):
        comp = Company.objects.create(name="Oracle", industry="Enterprise Software")
        drive = CampusDrive.objects.create(
            company=comp,
            recruitment_year=2026,
            eligibility_summary="B.Tech CPI >= 7.0"
        )
        unverified_user = User.objects.create_user(
            password="password123",
            username="CampusExplorer_1"
        )
        verified_user = User.objects.create_user(
            password="password123",
            username="CampusExplorer_2",
            email="202201001@dau.ac.in",
            is_verified_contributor=True
        )
        return {
            'company': comp,
            'drive': drive,
            'unverified_user': unverified_user,
            'verified_user': verified_user,
        }

    def test_unverified_user_fails_permission_check(self, setup_entities):
        # Arrange
        unverified_user = setup_entities['unverified_user']
        perm = IsVerifiedContributor()

        class FakeRequest:
            user = unverified_user

        # Act & Assert: Unverified user is rejected by permission check
        assert perm.has_permission(FakeRequest(), None) is False

    def test_verified_user_passes_permission_check(self, setup_entities):
        # Arrange
        verified_user = setup_entities['verified_user']
        perm = IsVerifiedContributor()

        class FakeRequest:
            user = verified_user

        # Act & Assert: Verified contributor passes barrier
        assert perm.has_permission(FakeRequest(), None) is True

    def test_alumni_review_barrier_requires_approved_declaration(self, setup_entities):
        # Arrange: User with verified email but no approved alumni declaration
        verified_user = setup_entities['verified_user']
        perm = IsAlumniContributor()

        class FakeRequest:
            user = verified_user

        # Act & Assert: Rejected until declaration is approved
        assert perm.has_permission(FakeRequest(), None) is False

        # Now approve declaration
        verified_user.is_alumni_qualified = True
        verified_user.save()

        assert perm.has_permission(FakeRequest(), None) is True
