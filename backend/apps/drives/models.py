from django.db import models
from django.conf import settings
from apps.common.enums import PublicationStatus, PUBLIC_VISIBLE_STATUSES
from apps.companies.models import Company
from apps.common.enums import RoundType, Difficulty


class RecruitmentCycle(models.Model):
    """
    Administrator-managed recruitment cycle (e.g., 2026-27 -> start_year=2026, end_year=2027).
    Only one cycle may be designated current at a time.
    """
    LIFECYCLE_CHOICES = [
        ("UPCOMING", "Upcoming"),
        ("ONGOING", "Ongoing"),
        ("COMPLETED", "Completed"),
        ("ARCHIVED", "Archived"),
    ]

    start_year = models.PositiveIntegerField()
    end_year = models.PositiveIntegerField()
    label = models.CharField(max_length=32, unique=True)
    is_current = models.BooleanField(default=False)
    lifecycle_status = models.CharField(
        max_length=20, choices=LIFECYCLE_CHOICES, default="UPCOMING"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-end_year", "-start_year"]
        constraints = [
            models.UniqueConstraint(
                fields=["is_current"],
                condition=models.Q(is_current=True),
                name="unique_current_recruitment_cycle",
            ),
            models.CheckConstraint(
                condition=models.Q(end_year__gte=models.F("start_year")),
                name="recruitmentcycle_valid_years",
            ),
        ]

    def __str__(self):
        return self.label


class CampusDrive(models.Model):
    """
    A discrete, point-in-time recruitment event conducted by a specific Company
    at a specific University for a given recruitment cycle.
    """
    @classmethod
    def publicly_visible(cls):
        return cls.objects.filter(status__in=PUBLIC_VISIBLE_STATUSES)

    LIFECYCLE_STATUS_CHOICES = [
        ("UPCOMING", "Upcoming"),
        ("ONGOING", "Ongoing"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    ]

    status = models.CharField(max_length=32, choices=PublicationStatus.choices, default=PublicationStatus.PENDING, db_index=True)
    lifecycle_status = models.CharField(
        max_length=20, choices=LIFECYCLE_STATUS_CHOICES, default="UPCOMING", db_index=True
    )
    drive_title = models.CharField(
        max_length=120,
        blank=True,
        default="",
        help_text="Optional qualifier when a company conducts multiple distinct drives in the same cycle.",
    )
    reveal_identity = models.BooleanField(default=False)
    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='campus_drives'
    )
    recruitment_cycle = models.ForeignKey(
        RecruitmentCycle,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="campus_drives",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='authored_campus_drives',
        help_text="Author/contributor who initiated the drive record."
    )
    recruitment_year = models.PositiveIntegerField(
        help_text="Placement-season end year (e.g., 2026 for July 2025-June 2026 cycle; independent of student graduating class)."
    )
    eligibility_summary = models.TextField(
        blank=True,
        help_text="Academic, disciplinary, and cohort prerequisites."
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=PublicationStatus.values), name="campusdrive_valid_status"),
            models.UniqueConstraint(
                fields=["company", "recruitment_year", "drive_title"],
                name="unique_company_cycle_drive_title",
            ),
        ]
        ordering = ['-recruitment_year', 'company__name']

    def __str__(self):
        return f"{self.company.name} @ {settings.INSTITUTION_NAME} ({self.recruitment_year})"


class JobRole(models.Model):
    """
    A specific employment role offered by a Company during a Campus Drive,
    containing compensation disclosures.
    """
    ROLE_TYPE_CHOICES = [
        ('FULL_TIME', 'Full Time'),
        ('INTERNSHIP', 'Internship'),
        ('PPO', 'Pre-Placement Offer'),
    ]

    campus_drive = models.ForeignKey(
        CampusDrive,
        on_delete=models.CASCADE,
        related_name='job_roles'
    )
    title = models.CharField(max_length=200)
    role_type = models.CharField(max_length=50, choices=ROLE_TYPE_CHOICES, default='FULL_TIME')
    total_ctc = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Disclosed total CTC compensation in standard units."
    )
    base_salary = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Guaranteed fixed base salary."
    )
    monthly_stipend = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    job_location = models.CharField(max_length=200, blank=True)
    currency = models.CharField(max_length=10, default="INR")
    eligible_programmes = models.ManyToManyField(
        "universities.AcademicProgramme",
        blank=True,
        related_name="eligible_job_roles",
    )
    eligible_graduation_years = models.JSONField(
        default=list,
        blank=True,
        help_text="Explicit graduation years for INTERNSHIP or PPO roles.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(**{field + "__gte": 0}), name="jobrole_nonnegative_" + field)
            for field in ("total_ctc", "base_salary", "monthly_stipend")
        ]

    def __str__(self):
        return f"{self.title} ({self.role_type}) - {self.campus_drive}"


class SelectionProcess(models.Model):
    job_role = models.OneToOneField(JobRole, on_delete=models.CASCADE, related_name="selection_process")

    def __str__(self):
        return str(self.job_role)


class SelectionRound(models.Model):
    """
    An individual evaluation stage within a Campus Drive Selection Process.
    Guarantees strict 1-based contiguous sequence invariant.
    """
    selection_process = models.ForeignKey(
        SelectionProcess,
        on_delete=models.CASCADE,
        related_name='selection_rounds'
    )
    round_number = models.PositiveIntegerField(
        help_text="1-based contiguous sequential round number (Round 1, 2, ...)"
    )
    name = models.CharField(max_length=150, help_text="e.g., Online Assessment, Technical Interview 1")
    round_type = models.CharField(max_length=50, choices=RoundType.choices)
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.MEDIUM)
    duration_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Duration of evaluation round in minutes."
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('selection_process', 'round_number')
        constraints = [models.CheckConstraint(condition=models.Q(round_number__gte=1), name='selection_round_number_positive')]
        ordering = ['round_number']

    def __str__(self):
        return f"Round {self.round_number}: {self.name} ({self.selection_process})"

