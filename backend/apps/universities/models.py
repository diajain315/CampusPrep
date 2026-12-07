from django.db import models


class AcademicProgramme(models.Model):
    """
    Administrator-managed academic programme (e.g., B.Tech ICT, M.Sc. Data Science)
    with configurable duration used to derive expected graduation year.
    """
    DEGREE_LEVEL_CHOICES = [
        ("UNDERGRADUATE", "Undergraduate"),
        ("POSTGRADUATE", "Postgraduate"),
        ("DOCTORAL", "Doctoral"),
        ("OTHER", "Other"),
    ]

    name = models.CharField(max_length=120)
    code = models.CharField(max_length=32, unique=True)
    duration_years = models.PositiveSmallIntegerField()
    degree_level = models.CharField(
        max_length=20,
        choices=DEGREE_LEVEL_CHOICES,
        default="UNDERGRADUATE",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_years__gte=1) & models.Q(duration_years__lte=10),
                name="academicprogramme_valid_duration",
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"
