from django.db import transaction
from apps.drives.models import SelectionProcess, SelectionRound
from apps.common.exceptions import (
    SequenceGapException,
    DuplicateRoundNumberException,
    ProcessIncompleteException,
)


class DriveService:
    """
    Pure Python domain service encapsulating Business Rule 1:
    Selection Process Contiguity. Selection rounds must start at 1
    and be strictly contiguous without gaps.
    """

    @staticmethod
    def get_selection_process(process: SelectionProcess):
        """
        Retrieves the complete, ordered progression of stages for a Campus Drive.
        """
        return process.selection_rounds.order_by('round_number')

    @staticmethod
    @transaction.atomic
    def add_selection_round(
        process: SelectionProcess,
        round_number: int,
        name: str,
        round_type: str,
        difficulty: str = "MEDIUM",
        description: str = "",
        duration_minutes: int | None = None,
    ) -> SelectionRound:
        """
        Inserts a new Selection Round into the Drive, enforcing strict contiguity:
        Round numbers must be 1-based and strictly sequential (1, 2, 3...).
        Gaps (e.g., adding Round 3 when only Round 1 exists) raise SequenceGapException.
        Duplicates raise DuplicateRoundNumberException.
        """
        SelectionProcess.objects.select_for_update().get(pk=process.pk)
        existing_rounds = list(process.selection_rounds.values_list('round_number', flat=True).order_by('round_number'))
        if existing_rounds != list(range(1, len(existing_rounds) + 1)):
            raise SequenceGapException("Existing selection rounds contain a gap.")
        expected_next = len(existing_rounds) + 1

        if round_number in existing_rounds:
            raise DuplicateRoundNumberException(
                f"Round number {round_number} already exists for this Campus Drive."
            )

        if round_number != expected_next:
            raise SequenceGapException(
                f"Selection rounds must be strictly contiguous. Expected Round {expected_next}, but received {round_number}."
            )

        return SelectionRound.objects.create(
            selection_process=process,
            round_number=round_number,
            name=name,
            round_type=round_type,
            difficulty=difficulty,
            duration_minutes=duration_minutes,
            description=description,
        )

    @staticmethod
    @transaction.atomic
    def delete_selection_round(rnd: SelectionRound) -> None:
        """
        Deletes a SelectionRound under a process-level lock and re-sequences
        remaining rounds to preserve 1..N contiguity.
        """
        sp = SelectionProcess.objects.select_for_update().get(pk=rnd.selection_process_id)
        rnd.delete()
        for idx, r in enumerate(sp.selection_rounds.order_by("round_number"), start=1):
            if r.round_number != idx:
                r.round_number = idx
                r.save(update_fields=["round_number"])

    @staticmethod
    @transaction.atomic
    def reorder_selection_rounds(process: SelectionProcess, round_ids: list[int]) -> list[SelectionRound]:
        """
        Re-sequences rounds atomically so they remain 1..N contiguous.
        """
        SelectionProcess.objects.select_for_update().get(pk=process.pk)
        rounds = {r.id: r for r in process.selection_rounds.all()}
        if len(round_ids) != len(rounds) or set(round_ids) != set(rounds.keys()):
            raise SequenceGapException("Reorder list must contain all existing round IDs exactly once.")

        # Temporarily use high offsets to avoid unique constraint clash during permutation
        for idx, r_id in enumerate(round_ids, start=len(rounds)+1):
            r = rounds[r_id]
            r.round_number = idx
            r.save(update_fields=['round_number'])

        updated = []
        for idx, r_id in enumerate(round_ids, start=1):
            r = rounds[r_id]
            r.round_number = idx
            r.save(update_fields=['round_number'])
            updated.append(r)

        return updated

    @staticmethod
    def validate_selection_process(process: SelectionProcess) -> bool:
        """
        Validates that the selection process contains at least one round
        and that rounds are strictly numbered 1 to N without gaps.
        """
        round_numbers = list(process.selection_rounds.values_list('round_number', flat=True).order_by('round_number'))
        if not round_numbers:
            raise ProcessIncompleteException("A campus drive selection process must have at least one round.")

        expected = list(range(1, len(round_numbers) + 1))
        if round_numbers != expected:
            raise SequenceGapException(f"Selection round sequence has gaps or invalid numbering: {round_numbers} != {expected}")

        return True
