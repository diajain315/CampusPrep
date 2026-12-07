from django.core.management.base import BaseCommand
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from apps.users.models import User
from apps.workspace.models import PreparationTask
from apps.workspace.reminders import send_pending_task_reminder


class Command(BaseCommand):
    help = "Send email reminders to users with incomplete Preparation Tasks due today/overdue or reminder-enabled."

    def handle(self, *args, **options):
        today = timezone.localdate()
        pending_due_or_enabled = PreparationTask.objects.filter(
            user_id=OuterRef("pk"),
            is_completed=False,
        ).filter(Q(due_date__lte=today) | Q(reminder_enabled=True))
        users = User.objects.filter(
            is_active=True,
            is_banned=False,
            email__isnull=False,
        ).filter(Exists(pending_due_or_enabled))
        sent_count = 0
        for user in users:
            sent, _ = send_pending_task_reminder(user)
            if sent:
                sent_count += 1
        self.stdout.write(self.style.SUCCESS(f"Dispatched task reminders to {sent_count} user(s)."))
