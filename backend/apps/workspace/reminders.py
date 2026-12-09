from html import escape

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone

from apps.workspace.models import PreparationTask


def _recipient_greeting_name(user) -> str:
    """
    Return the recipient's display name:
    1. Full name (first + last) if non-empty
    2. First name if non-empty
    3. Generic "there"
    Never exposes username, Anonymous Username, student_id, or email.
    """
    first = (getattr(user, "first_name", "") or "").strip()
    last = (getattr(user, "last_name", "") or "").strip()
    full_name = f"{first} {last}".strip()
    if full_name:
        return full_name
    if first:
        return first
    return "there"


def _format_due_badge(task: PreparationTask, today) -> tuple[str, str]:
    if not task.due_date:
        return "", ""
    iso = task.due_date.strftime("%d %b %Y")
    if task.due_date < today:
        return f"OVERDUE ({iso})", "#b91c1c"
    if task.due_date == today:
        return f"DUE TODAY ({iso})", "#b45309"
    return f"Due {iso}", "#1e3a8a"


def send_pending_task_reminder(user, *, task_id=None):
    """
    Email a clean, branded HTML + plain-text summary of pending Preparation Tasks
    to the authenticated user. Returns (sent: bool, payload: dict).
    """
    if not user.email:
        return False, {"sent": False, "count": 0, "error": "No email address on file for this account."}

    qs = PreparationTask.objects.filter(user=user, is_completed=False).order_by(
        "due_date", "-is_important", "-created_at"
    )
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
    greeting_name = _recipient_greeting_name(user)
    frontend_base = (getattr(settings, "FRONTEND_BASE_URL", "http://localhost:5173") or "http://localhost:5173").rstrip("/")
    workspace_url = f"{frontend_base}/workspace"

    lines = [
        f"Hi {greeting_name},",
        "",
        f"You have {len(pending)} pending preparation {'task' if len(pending) == 1 else 'tasks'} in your CampusPrep Workspace:",
        "",
    ]

    task_rows_html = []
    for task in pending:
        tags = []
        badges_html = []
        if task.is_important:
            tags.append("Important")
            badges_html.append(
                '<span style="display:inline-block;background:#fef2f2;color:#b91c1c;border:1px solid #fecaca;'
                'border-radius:4px;padding:2px 8px;font-size:11px;font-weight:600;margin-right:6px;">Important</span>'
            )
        if task.company_name:
            tags.append(task.company_name)
            badges_html.append(
                f'<span style="display:inline-block;background:#eff6ff;color:#1e3a8a;border:1px solid #bfdbfe;'
                f'border-radius:4px;padding:2px 8px;font-size:11px;font-weight:600;margin-right:6px;">'
                f'{escape(task.company_name)}</span>'
            )
        due_label, due_color = _format_due_badge(task, today)
        if due_label:
            tags.append(due_label)
            badges_html.append(
                f'<span style="display:inline-block;background:#f8fafc;color:{due_color};border:1px solid #e2e8f0;'
                f'border-radius:4px;padding:2px 8px;font-size:11px;font-weight:600;">{escape(due_label)}</span>'
            )

        suffix = f" [{' | '.join(tags)}]" if tags else ""
        lines.append(f"- {task.title}{suffix}")

        desc = (getattr(task, "description", "") or "").strip()
        desc_html = (
            f'<div style="margin-top:4px;font-size:13px;color:#475569;line-height:1.4;">{escape(desc)}</div>'
            if desc
            else ""
        )
        badges_block = f'<div style="margin-top:6px;">{"".join(badges_html)}</div>' if badges_html else ""
        task_rows_html.append(
            f'<tr><td style="padding:12px 14px;border-bottom:1px solid #e2e8f0;">'
            f'<div style="font-size:15px;font-weight:600;color:#0f172a;">{escape(task.title)}</div>'
            f'{desc_html}{badges_block}</td></tr>'
        )

    lines.extend([
        "",
        f"View your Personal Placement Workspace: {workspace_url}",
        "",
        "Best regards,",
        "CampusPrep Team",
    ])

    subject = (
        f"CampusPrep Reminder: {pending[0].title}"
        if len(pending) == 1
        else f"CampusPrep Reminder: {len(pending)} pending preparation tasks"
    )
    text_body = "\n".join(lines)
    safe_greeting = escape(greeting_name)
    safe_workspace_url = escape(workspace_url, quote=True)
    count_label = f"{len(pending)} pending preparation {'task' if len(pending) == 1 else 'tasks'}"

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"></head>
<body style="margin:0;padding:0;background-color:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#f1f5f9;padding:24px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:600px;background-color:#ffffff;border-radius:8px;overflow:hidden;border:1px solid #e2e8f0;">
          <tr>
            <td style="background-color:#0f2b4c;padding:20px 24px;">
              <div style="font-size:20px;font-weight:700;color:#ffffff;letter-spacing:-0.2px;">CampusPrep</div>
              <div style="font-size:12px;color:#cbd5e1;margin-top:2px;">Placement Intelligence &amp; Preparation Workspace</div>
            </td>
          </tr>
          <tr>
            <td style="padding:24px;">
              <p style="margin:0 0 12px 0;font-size:16px;font-weight:600;color:#0f172a;">Hi {safe_greeting},</p>
              <p style="margin:0 0 18px 0;font-size:14px;color:#334155;line-height:1.5;">
                You have <strong>{escape(count_label)}</strong> in your CampusPrep Workspace:
              </p>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="border:1px solid #e2e8f0;border-radius:6px;border-collapse:collapse;">
                {"".join(task_rows_html)}
              </table>
              <table role="presentation" cellspacing="0" cellpadding="0" style="margin:24px 0 16px 0;">
                <tr>
                  <td align="center" bgcolor="#0f2b4c" style="border-radius:6px;">
                    <a href="{safe_workspace_url}" target="_blank" style="display:inline-block;padding:12px 22px;font-size:14px;font-weight:600;color:#ffffff;text-decoration:none;">
                      View My Workspace
                    </a>
                  </td>
                </tr>
              </table>
              <p style="margin:0;font-size:13px;color:#64748b;line-height:1.5;">
                Stay consistent with your preparation. Wishing you the best for your upcoming drives!
              </p>
            </td>
          </tr>
          <tr>
            <td style="background-color:#f8fafc;padding:14px 24px;border-top:1px solid #e2e8f0;font-size:12px;color:#64748b;">
              CampusPrep &bull; Dhirubhai Ambani University Placement Portal
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    msg.attach_alternative(html_body, "text/html")
    msg.send(fail_silently=False)

    now = timezone.now()
    PreparationTask.objects.filter(pk__in=[t.pk for t in pending]).update(last_reminded_at=now)
    brevo_enabled = bool(getattr(settings, "BREVO_API_KEY", "")) and bool(
        getattr(settings, "EMAIL_DELIVERY_ENABLED", True)
    )
    mode = "brevo_https" if brevo_enabled else "console"
    msg_text = (
        f"Reminder email accepted by Brevo for {user.email} ({len(pending)} pending)."
        if brevo_enabled
        else f"Reminder generated for {user.email} ({len(pending)} pending). Configure BREVO_API_KEY for live inbox delivery."
    )
    return True, {
        "sent": True,
        "count": len(pending),
        "recipient": user.email,
        "deliveryMode": mode,
        "remindedAt": now.isoformat(),
        "message": msg_text,
    }
