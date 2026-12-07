from re import fullmatch
from uuid import uuid4
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower, Trim
from apps.common.enums import DeclarationStatus


class User(AbstractUser):
    """
    Platform User model with strict separation between Private Account Identity
    and Public Display Identity.
    """
    google_sub = models.CharField(max_length=255, null=True, blank=True, unique=True)
    is_banned = models.BooleanField(default=False)
    email = models.EmailField(unique=True, blank=True, null=True)
    student_id = models.CharField(max_length=254, unique=True, null=True, blank=True)
    name_updated_at = models.DateTimeField(null=True, blank=True)
    academic_programme = models.ForeignKey(
        "universities.AcademicProgramme",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="students",
    )
    academic_onboarding_completed_at = models.DateTimeField(null=True, blank=True)
    graduation_year_override = models.PositiveIntegerField(null=True, blank=True)
    is_verified_contributor = models.BooleanField(
        default=False,
        help_text="True if user has validated control of an active institutional email."
    )
    is_alumni_qualified = models.BooleanField(
        default=False,
        help_text="True if an Alumni Qualification Declaration has been reviewed and approved by a Moderator."
    )
    is_moderator = models.BooleanField(
        default=False,
        help_text="Authorized to review pending submissions, request revisions, and resolve reports."
    )
    is_administrator = models.BooleanField(
        default=False,
        help_text="Platform manager responsible for institutions, company seed data, and role assignments."
    )

    def save(self, *args, **kwargs):
        if self._state.adding:
            self.username = f"CampusExplorer_{uuid4().hex}"
        self.email = self.email.strip().lower() if self.email else None
        if self.email and not self.student_id:
            local_part, _, domain = self.email.partition("@")
            if domain == "dau.ac.in" and fullmatch(r"[0-9]+", local_part):
                self.student_id = local_part
        if self.student_id and not self.academic_programme_id:
            from apps.users.programme_parser import resolve_programme_from_student_id
            from django.utils import timezone

            programme = resolve_programme_from_student_id(self.student_id)
            if programme:
                self.academic_programme = programme
                if self.academic_onboarding_completed_at is None:
                    self.academic_onboarding_completed_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def joining_batch(self):
        if self.student_id and len(self.student_id) >= 4 and self.student_id[:4].isdigit():
            return int(self.student_id[:4])
        return None

    @property
    def batch_year(self):
        return self.joining_batch

    @property
    def expected_graduation_year(self):
        if self.graduation_year_override:
            return self.graduation_year_override
        if self.joining_batch and self.academic_programme_id and self.academic_programme:
            return self.joining_batch + self.academic_programme.duration_years
        return None

    class Meta(AbstractUser.Meta):
        constraints = [models.CheckConstraint(condition=models.Q(email=Lower(Trim("email"))), name="users_email_normalized")]

    def __str__(self):
        return self.username


class AlumniQualificationDeclaration(models.Model):
    """
    Formal declaration submitted by a contributor detailing graduation year, degree program,
    and verified employment history. Requires Moderator review before granting Alumni Contributor status.
    """
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='alumni_declarations'
    )
    graduation_year = models.PositiveIntegerField()
    degree_program = models.CharField(max_length=120)
    employer_name = models.CharField(max_length=200)
    job_title = models.CharField(max_length=150)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    declaration_status = models.CharField(
        max_length=32,
        choices=DeclarationStatus.choices,
        default=DeclarationStatus.PENDING,
        db_index=True,
        help_text="Review lifecycle state (PENDING, APPROVED, REJECTED, CHANGES_REQUESTED)."
    )
    reviewed_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='approved_alumni_declarations'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


    def __str__(self):
        return f"Declaration: {self.user.username} @ {self.employer_name} ({self.declaration_status})"

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(declaration_status__in=DeclarationStatus.values), name="alumniqualificationdeclaration_valid_status"),
        ]


class AdminAuditLog(models.Model):
    """
    Immutable audit trail for sensitive administrative actions (name corrections,
    programme overrides, graduation year overrides, role changes, bans, cycle changes).
    """
    actor = models.ForeignKey(
        User,
        null=True,
        on_delete=models.SET_NULL,
        related_name="admin_audit_logs",
    )
    action = models.CharField(max_length=80, db_index=True)
    target_type = models.CharField(max_length=60)
    target_id = models.CharField(max_length=64)
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} on {self.target_type}:{self.target_id}"
