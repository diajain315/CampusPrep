from apps.common.enums import PublicationStatus
from django.db import models
from apps.common.mixins import ContributedContentMixin
from apps.common.enums import CandidateOutcome
from apps.drives.models import JobRole, SelectionRound


class InterviewExperience(ContributedContentMixin):
    """
    A structured, first-hand account submitted by a candidate detailing their
    participation in a specific Campus Drive.
    Subject to Pre-publication Moderation.
    """
    job_role = models.ForeignKey(
        JobRole,
        on_delete=models.CASCADE,
        related_name='interview_experiences'
    )
    candidate_outcome = models.CharField(
        max_length=20,
        choices=CandidateOutcome.choices,
        help_text="Final recruitment result (OFFERED, REJECTED, WITHDREW)."
    )
    overall_feedback = models.TextField(
        help_text="Candidate's comprehensive account and general reflections."
    )
    preparation_advice = models.TextField(
        blank=True,
        help_text="Recommended preparation strategies and resources."
    )
    participation_confirmed = models.BooleanField(
        default=False,
        help_text="Contributor confirmed actual participation in this recruitment process.",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(status__in=PublicationStatus.values), name="interviewexperience_valid_status"),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f"Experience: {self.job_role.campus_drive} ({self.candidate_outcome}) by {self.author.username}"


class RoundInterviewDetail(models.Model):
    """
    The breakdown within an Interview Experience detailing questions asked,
    topics assessed, and candidate approach for a specific Selection Round.
    """
    interview_experience = models.ForeignKey(
        InterviewExperience,
        on_delete=models.CASCADE,
        related_name='round_details'
    )
    selection_round = models.ForeignKey(
        SelectionRound,
        on_delete=models.CASCADE,
        related_name='candidate_details'
    )
    questions_asked = models.TextField(
        help_text="Coding questions, system design prompts, or behavioral questions asked."
    )
    topics_covered = models.TextField(
        blank=True,
        help_text="Core technical or functional topics assessed."
    )
    candidate_approach = models.TextField(
        blank=True,
        help_text="Strategy and explanation used by candidate."
    )
    tips = models.TextField(blank=True)

    class Meta:
        unique_together = ('interview_experience', 'selection_round')
        ordering = ['selection_round__round_number']

    def clean(self):
        super().clean()
        if hasattr(self, 'selection_round') and hasattr(self, 'interview_experience'):
            if self.selection_round.selection_process.job_role_id != self.interview_experience.job_role_id:
                from django.core.exceptions import ValidationError
                raise ValidationError(
                    "SelectionRound must belong to the same JobRole as the InterviewExperience."
                )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Detail for Round {self.selection_round.round_number} ({self.interview_experience_id})"


