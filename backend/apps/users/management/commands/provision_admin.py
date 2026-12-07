import getpass
import sys

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.users.models import AdminAuditLog, User


class Command(BaseCommand):
    help = "Securely provision a Super Administrator or Placement Cell Administrator account."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Admin login username.")
        parser.add_argument("--email", required=False, default="", help="Optional contact email.")
        parser.add_argument(
            "--superadmin",
            action="store_true",
            help="Grant Super Administrator privileges (is_superuser + is_staff + is_administrator).",
        )
        parser.add_argument(
            "--password-stdin",
            action="store_true",
            help="Read password from stdin instead of interactive prompt.",
        )

    def handle(self, *args, **options):
        username = options["username"].strip()
        email = (options["email"] or "").strip().lower() or None
        is_super = bool(options["superadmin"])

        if not username:
            raise CommandError("Username cannot be empty.")

        if options["password_stdin"]:
            password = sys.stdin.readline().rstrip("\r\n")
        else:
            password = getpass.getpass("Password: ")
            confirm = getpass.getpass("Confirm password: ")
            if password != confirm:
                raise CommandError("Passwords do not match.")

        if len(password) < 10:
            raise CommandError("Password must be at least 10 characters long.")

        with transaction.atomic():
            if User.objects.filter(username=username).exists():
                raise CommandError(f"User with username '{username}' already exists.")
            user = User(
                username=username,
                email=email,
                is_administrator=True,
                is_moderator=True,
                is_staff=is_super,
                is_superuser=is_super,
                is_active=True,
            )
            user.set_password(password)
            # Bypass User.save() auto-username generation by saving via Model.save
            super(User, user).save()
            AdminAuditLog.objects.create(
                actor=None,
                action="PROVISION_ADMIN",
                target_type="User",
                target_id=str(user.pk),
                details={"username": username, "superadmin": is_super},
            )

        role_label = "Super Administrator" if is_super else "Placement Cell Administrator"
        self.stdout.write(self.style.SUCCESS(f"Provisioned {role_label}: {username}"))
