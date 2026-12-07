from django.db import transaction
from django.apps import apps
from apps.common.targets import PUBLICATION_TARGETS, resolve_target
from django.utils import timezone
from django.core.exceptions import PermissionDenied, ObjectDoesNotExist
from apps.moderation.models import ContentReport, ModerationAction, ContentRevision
from apps.common.enums import (
    PublicationStatus,
    RevisionStatus,
    ReportSeverity,
    ModerationActionType,
)


class ModerationService:
    """
    Pure Python domain service encapsulating moderation workflows:
    - Pre-publication review
    - Risk-aware report triage (Business Rule 2)
    - Content revision merging and live record preservation (Business Rule 5)
    """

    @staticmethod
    def _resolve_model(content_type: str):
        """
        Resolves content_type string (e.g. 'interviewexperience', 'companyreview', 'companyproposal')
        to its Django model class.
        """
        if content_type not in PUBLICATION_TARGETS:
            raise ValueError("Unsupported publication target.")
        return apps.get_model(PUBLICATION_TARGETS[content_type])

    @classmethod
    def resolve_record_owner_id(cls, instance) -> int | None:
        """
        Resolves the owning user ID across distinct model schemas:
        - author_id (InterviewExperience, CompanyReview, ContentRevision, CampusDrive, CompanyProposal)
        - user_id (AlumniQualificationDeclaration, PreparationTask, Bookmark)
        - proposer_id (fallback for proposal models)
        """
        if hasattr(instance, 'author_id') and instance.author_id is not None:
            return instance.author_id
        if hasattr(instance, 'user_id') and instance.user_id is not None:
            return instance.user_id
        if hasattr(instance, 'proposer_id') and instance.proposer_id is not None:
            return instance.proposer_id
        return None

    @classmethod
    @transaction.atomic
    def review_submission(cls, moderator, instance, new_status: str, feedback: str = "") -> ModerationAction:
        """
        Executes a formal moderator review on a moderatable instance.
        Transitions instance status and creates an auditable ModerationAction.
        """
        if not (moderator.is_moderator or moderator.is_staff or moderator.is_superuser):
            raise PermissionDenied("User is not authorized to perform moderation actions.")

        owner_id = cls.resolve_record_owner_id(instance)
        if owner_id is not None and owner_id == moderator.id:
            raise PermissionDenied("A moderator cannot moderate their own submission (Anti-Self-Approval Invariant).")

        transitions = {
            "PENDING": {"APPROVED", "REJECTED", "CHANGES_REQUESTED"},
            "UNDER_REVIEW": {"APPROVED", "REMOVED", "REJECTED", "CHANGES_REQUESTED"},
            "CHANGES_REQUESTED": {"PENDING"},
            "DRAFT": {"PENDING"},
            "APPROVED": {"UNDER_REVIEW", "REMOVED"},
            "REPORTED": {"UNDER_REVIEW", "REMOVED", "APPROVED"},
        }
        instance = type(instance).objects.select_for_update().get(pk=instance.pk)
        prev_status = instance.status
        if new_status not in transitions.get(prev_status, set()) or new_status not in ModerationActionType.values:
            raise ValueError("Invalid moderation transition.")
        instance.status = new_status
        instance.save(update_fields=['status', 'updated_at'])

        action = ModerationAction.objects.create(
            moderator=moderator,
            content_type=instance._meta.model_name,
            object_id=instance.id,
            action_taken=new_status if new_status in ModerationActionType.values else ModerationActionType.APPROVED,
            previous_status=prev_status,
            new_status=new_status,
            feedback=feedback
        )
        return action

    @classmethod
    @transaction.atomic
    def review_declaration(cls, moderator, declaration, new_status: str, feedback: str = "") -> ModerationAction:
        """
        Executes formal review on an AlumniQualificationDeclaration.
        Enforces Anti-Self-Approval Invariant.
        """
        if not (moderator.is_moderator or moderator.is_staff or moderator.is_superuser):
            raise PermissionDenied("User is not authorized to perform moderation actions.")

        owner_id = cls.resolve_record_owner_id(declaration)
        if owner_id is not None and owner_id == moderator.id:
            raise PermissionDenied("A moderator cannot moderate their own submission (Anti-Self-Approval Invariant).")

        if declaration.declaration_status != "PENDING" or new_status not in {"APPROVED", "REJECTED", "CHANGES_REQUESTED"}:
            raise ValueError("Invalid declaration transition.")
        prev_status = declaration.declaration_status
        declaration.declaration_status = new_status
        declaration.reviewed_by = moderator
        declaration.reviewed_at = timezone.now()
        declaration.save()

        if new_status == 'APPROVED':
            declaration.user.is_alumni_qualified = True
            declaration.user.save(update_fields=['is_alumni_qualified'])

        action = ModerationAction.objects.create(
            moderator=moderator,
            content_type=declaration._meta.model_name,
            object_id=declaration.id,
            action_taken=new_status if new_status in ModerationActionType.values else ModerationActionType.APPROVED,
            previous_status=prev_status,
            new_status=new_status,
            feedback=feedback
        )
        return action

    @classmethod
    @transaction.atomic
    def review_proposal(cls, moderator, proposal, new_status: str, feedback: str = "") -> ModerationAction:
        """
        Executes formal review on a CompanyProposal.
        Enforces Anti-Self-Approval Invariant.
        """
        if not (moderator.is_moderator or moderator.is_staff or moderator.is_superuser):
            raise PermissionDenied("User is not authorized to perform moderation actions.")

        owner_id = cls.resolve_record_owner_id(proposal)
        if owner_id is not None and owner_id == moderator.id:
            raise PermissionDenied("A moderator cannot moderate their own submission (Anti-Self-Approval Invariant).")

        if proposal.proposal_status != "PENDING" or new_status not in {"APPROVED", "REJECTED"}:
            raise ValueError("Invalid proposal transition.")
        prev_status = proposal.proposal_status
        proposal.proposal_status = new_status
        proposal.save(update_fields=['proposal_status', 'updated_at'])

        action = ModerationAction.objects.create(
            moderator=moderator,
            content_type=proposal._meta.model_name,
            object_id=proposal.id,
            action_taken=new_status if new_status in ModerationActionType.values else ModerationActionType.APPROVED,
            previous_status=prev_status,
            new_status=new_status,
            feedback=feedback
        )
        return action

    @classmethod
    @transaction.atomic
    def submit_content_report(
        cls,
        reporter,
        content_type: str,
        object_id: int,
        reason: str,
        severity: str = ReportSeverity.MEDIUM,
        details: str = ""
    ) -> ContentReport:
        """
        Enforces Business Rule 2: Risk-Aware Moderation.
        - If severity is URGENT: The target record is immediately quarantined to UNDER_REVIEW
          (hidden from public indexing).
        - If severity is LOW, MEDIUM, or HIGH: The target record's status becomes REPORTED
          (retains public visibility pending moderator triage).
        """
        report = ContentReport.objects.create(
            reporter=reporter,
            content_type=content_type,
            object_id=object_id,
            reason=reason,
            severity=severity,
            details=details
        )

        model_cls = cls._resolve_model(content_type)
        try:
            target = model_cls.objects.get(id=object_id)
            if severity == ReportSeverity.URGENT:
                target.status = PublicationStatus.UNDER_REVIEW
            else:
                if target.status == PublicationStatus.APPROVED:
                    target.status = PublicationStatus.REPORTED
            target.save(update_fields=['status', 'updated_at'])
        except model_cls.DoesNotExist:
            pass

        return report

    @classmethod
    @transaction.atomic
    def triage_report(cls, moderator, report_id: int, action: str, resolution_notes: str = "") -> ContentReport:
        """
        Triages an outstanding ContentReport. Resolves the report and optionally
        updates the target record's publication status.
        """
        if not (moderator.is_moderator or moderator.is_staff or moderator.is_superuser):
            raise PermissionDenied("User is not authorized to triage reports.")

        report = ContentReport.objects.select_for_update().get(id=report_id)
        target = resolve_target(PUBLICATION_TARGETS, report.content_type, report.object_id)
        if target.author_id == moderator.pk or report.reporter_id == moderator.pk:
            raise PermissionDenied("Cannot triage own content or report.")
        if action not in {"DISMISS", "REMOVE", "QUARANTINE"} or report.report_status != "PENDING":
            raise ValueError("Invalid report transition.")
        report.report_status = "REPORT_DISMISSED" if action == "DISMISS" else "ACTION_TAKEN"
        report.resolved_by = moderator
        report.resolved_at = timezone.now()
        report.resolution_notes = resolution_notes
        report.save()

        # Update target status based on action
        model_cls = cls._resolve_model(report.content_type)
        try:
            target = model_cls.objects.get(id=report.object_id)
            if action == 'DISMISS':
                target.status = PublicationStatus.APPROVED
            elif action == 'REMOVE':
                target.status = PublicationStatus.REMOVED
            elif action == 'QUARANTINE':
                target.status = PublicationStatus.UNDER_REVIEW
            target.save(update_fields=['status', 'updated_at'])
        except model_cls.DoesNotExist:
            pass

        return report

    @classmethod
    def create_revision(cls, author, instance, proposed_payload: dict) -> ContentRevision:
        """
        Enforces Business Rule 5: Content Revision Traceability.
        When author edits an already APPROVED record:
        - The live record remains in APPROVED state without disruption.
        - A ContentRevision record is created in PENDING_REVISION for moderator review.
        """
        if instance.status != PublicationStatus.APPROVED:
            raise ValueError("Revisions can only be submitted for already APPROVED live records.")

        if instance.author_id != author.pk:
            raise PermissionDenied("Only the author can submit a revision.")
        cls._validate_revision(instance, proposed_payload)
        revision = ContentRevision.objects.create(
            author=author,
            content_type=instance._meta.model_name,
            object_id=instance.id,
            revision_status=RevisionStatus.PENDING_REVISION,
            proposed_payload=proposed_payload
        )
        return revision

    @staticmethod
    def _validate_revision(instance, payload):
        allowed = {
            "campusdrive": {"eligibility_summary"},
            "interviewexperience": {"overall_feedback", "preparation_advice", "candidate_outcome"},
            "companyreview": {"pros", "cons", "work_life_rating", "culture_rating", "growth_rating", "compensation_rating"},
            "preparationresource": {"title", "content", "url", "tags", "resource_type"},
        }
        if not payload or not set(payload) <= allowed.get(instance._meta.model_name, set()):
            raise ValueError("Unsupported revision fields.")

    @classmethod
    @transaction.atomic
    def merge_revision(cls, moderator, revision_id: int) -> bool:
        """
        Applies a pending revision's proposed payload to the live record.
        Marks revision as MERGED and logs moderation action.
        """
        if not (moderator.is_moderator or moderator.is_staff or moderator.is_superuser):
            raise PermissionDenied("Only moderators can merge content revisions.")

        revision = ContentRevision.objects.select_for_update().get(id=revision_id)
        if cls.resolve_record_owner_id(revision) == moderator.id:
            raise PermissionDenied("A moderator cannot moderate their own submission (Anti-Self-Approval Invariant).")

        model_cls = cls._resolve_model(revision.content_type)
        target = model_cls.objects.get(id=revision.object_id)
        if cls.resolve_record_owner_id(target) == moderator.id:
            raise PermissionDenied("A moderator cannot moderate their own submission (Anti-Self-Approval Invariant).")

        if revision.revision_status != "PENDING_REVISION" or target.status != "APPROVED":
            raise ValueError("Revision cannot be merged.")
        cls._validate_revision(target, revision.proposed_payload)
        # Apply payload
        update_fields = []
        for key, value in revision.proposed_payload.items():
            if hasattr(target, key):
                setattr(target, key, value)
                update_fields.append(key)

        if update_fields:
            target.full_clean()
            target.save()

        revision.revision_status = RevisionStatus.MERGED
        revision.save(update_fields=['revision_status', 'updated_at'])

        ModerationAction.objects.create(
            moderator=moderator,
            content_type=revision.content_type,
            object_id=revision.object_id,
            action_taken=ModerationActionType.MERGE_REVISION,
            previous_status=PublicationStatus.APPROVED,
            new_status=PublicationStatus.APPROVED,
            feedback=f"Merged revision #{revision.id}"
        )
        return True

    @staticmethod
    def get_queue():
        """
        Retrieves pending submissions, revisions, and reported items.
        """
        return {
            'pending_reports': ContentReport.objects.filter(report_status="PENDING"),
            'pending_revisions': ContentRevision.objects.filter(revision_status=RevisionStatus.PENDING_REVISION),
        }
