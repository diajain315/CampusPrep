import json
from datetime import timedelta

import pytest
from django.core import mail
from django.core.management import call_command
from django.test import Client
from django.utils import timezone

from apps.companies.models import Company
from apps.users.models import User
from apps.workspace.models import PreparationTask


def _create_verified_user(email, password="StrongPass123!"):
    user = User(email=email, is_verified_contributor=True, is_active=True)
    user.set_password(password)
    user.save()
    return user


@pytest.mark.django_db
def test_workspace_todo_metadata_bookmarks_and_email_reminders(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    user_a = _create_verified_user("202301501@dau.ac.in")
    user_b = _create_verified_user("202301502@dau.ac.in")
    company = Company.objects.create(name="Stripe", slug="stripe", industry="FinTech")

    client = Client()
    client.force_login(user_a)

    # Create task with Microsoft To Do fields
    today_iso = timezone.localdate().isoformat()
    create_res = client.post(
        "/api/v1/workspace/tasks/",
        data=json.dumps({
            "title": "Revise Graph Algorithms",
            "targetDate": today_iso,
            "companyName": "Stripe",
            "category": "DSA",
            "isImportant": True,
            "reminderEnabled": True,
        }),
        content_type="application/json",
    )
    assert create_res.status_code == 201, create_res.content
    task = create_res.json()
    assert task["companyName"] == "Stripe"
    assert task["category"] == "DSA"
    assert task["isImportant"] is True
    assert task["reminderEnabled"] is True

    # Toggle important flag via PATCH
    patch_res = client.patch(
        f"/api/v1/workspace/tasks/{task['id']}/",
        data=json.dumps({"isImportant": False}),
        content_type="application/json",
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["isImportant"] is False

    # Other user cannot update or delete user_a's task
    client.force_login(user_b)
    assert client.patch(
        f"/api/v1/workspace/tasks/{task['id']}/",
        data=json.dumps({"isCompleted": True}),
        content_type="application/json",
    ).status_code == 404

    # Bookmark toggle persists cleanly
    client.force_login(user_a)
    bm_res = client.post(
        "/api/v1/workspace/bookmarks/toggle/",
        data=json.dumps({
            "contentType": "COMPANY",
            "objectId": str(company.id),
            "title": "Stripe",
            "subtitle": "FinTech",
            "link": "/companies/stripe",
        }),
        content_type="application/json",
    )
    assert bm_res.status_code == 200
    assert bm_res.json()["bookmarked"] is True
    overview = client.get("/api/v1/workspace/").json()
    assert len(overview["bookmarks"]) == 1
    assert overview["bookmarks"][0]["title"] == "Stripe"

    # Send email reminder for pending task
    mail.outbox.clear()
    rem_res = client.post("/api/v1/workspace/reminders/send/", data="{}", content_type="application/json")
    assert rem_res.status_code == 200
    rem_data = rem_res.json()
    assert rem_data["sent"] is True
    assert rem_data["count"] == 1
    assert rem_data["recipient"] == "202301501@dau.ac.in"
    assert len(mail.outbox) == 1
    assert "Revise Graph Algorithms" in mail.outbox[0].body
    assert "Stripe" in mail.outbox[0].body

    # Management command sends digest for overdue/reminder-enabled tasks only
    # (and does not cross-match completed overdue tasks with future unreminded tasks)
    user_c = _create_verified_user("202301503@dau.ac.in")
    PreparationTask.objects.create(
        user=user_c,
        title="Completed Yesterday",
        due_date=timezone.localdate() - timedelta(days=1),
        is_completed=True,
        reminder_enabled=False,
    )
    PreparationTask.objects.create(
        user=user_c,
        title="Future Task Without Bell",
        due_date=timezone.localdate() + timedelta(days=3),
        is_completed=False,
        reminder_enabled=False,
    )
    PreparationTask.objects.create(
        user=user_b,
        title="Practice Behavioral Prompts",
        due_date=timezone.localdate() - timedelta(days=1),
        reminder_enabled=True,
    )
    mail.outbox.clear()
    call_command("send_task_reminders")
    assert len(mail.outbox) == 2
    assert all("202301503@dau.ac.in" not in m.to for m in mail.outbox)

    # Completing task prevents unnecessary reminder
    client.patch(f"/api/v1/workspace/tasks/{task['id']}/", data=json.dumps({"isCompleted": True}), content_type="application/json")
    done_rem = client.post("/api/v1/workspace/reminders/send/", data="{}", content_type="application/json")
    assert done_rem.status_code == 200
    assert done_rem.json()["sent"] is False
