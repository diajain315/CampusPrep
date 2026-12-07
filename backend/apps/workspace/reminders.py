from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from apps.workspace.models import PreparationTask


def send_pending_task_reminder(user, *, task_id=None):
    """
    Email a clean summary of pending Preparation Tasks to the authenticated user.
    Returns (sent: bool, payload: dict).
    """
    if not user.email:
        return False, {"sent": False, "count": 0, "error": "No email address on file for this account."}

    qs = PreparationTask.objects.filter(user=user, is_completed=False).order_by("due_date", "-is_important", "-created_at")
    if task_id is not None:
        qs = qs.filter(pk=task_id)

    pending = list(qs)
    if not pending:
        return False, {
            "sent": False,
            "count": 0,
            "recipient": user.email,
            "message": "All preparation tasks are completed — nothing pending to remind.",
        }

    today = timezone.localdate()
    lines = [
        f"Hi {user.first_name or user.username},",
        "",
        f"You have {len(pending)} pending preparation {'task' if len(pending) == 1 else 'tasks'} in your CampusPrep Workspace:",
        "",
    ]

    for task in pending:
        tags = []
        if task.is_important:
            tags.append("Important")
        if task.company_name:
            tags.append(task.company_name)
        if task.due_date:
            if task.due_date < today:
                tags.append(f"OVERDUE ({task.due_date.isoformat()})")
            elif task.due_date == today:
                tags.append(f"DUE TODAY ({task.due_date.isoformat()})")
            else:
                tags.append(f"Due {task.due_date.isoformat()}")
        suffix = f" [{' | '.join(tags)}]" if tags else ""
        lines.append(f"- {task.title}{suffix}")

    lines.extend([
        "",
        "Open your Personal Placement Workspace on CampusPrep to update your checklist.",
    ])

    subject = (
        f"CampusPrep Reminder: {pending[0].title}"
        if len(pending) == 1
        else f"CampusPrep Reminder: {len(pending)} pending preparation tasks"
    )
    body = "\n".join(lines)

    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )

    now = timezone.now()
    PreparationTask.objects.filter(pk__in=[t.pk for t in pending]).update(last_reminded_at=now)
    smtp_enabled = bool(getattr(settings, "EMAIL_HOST", ""))
    mode = "smtp" if smtp_enabled else "console"
    msg = (
        f"Reminder email sent to {user.email} ({len(pending)} pending)."
        if smtp_enabled
        else f"Reminder generated for {user.email} ({len(pending)} pending). Configure EMAIL_HOST in .env for live inbox delivery."
    )
    return True, {
        "sent": True,
        "count": len(pending),
        "recipient": user.email,
        "deliveryMode": mode,
        "remindedAt": now.isoformat(),
        "message": msg,
    }
