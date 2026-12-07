from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings


class Command(BaseCommand):
    help = "Send a controlled test email to one explicitly authorized recipient via configured EMAIL_BACKEND."

    def add_arguments(self, parser):
        parser.add_argument("--to", required=True, help="Explicitly authorized recipient email address.")

    def handle(self, *args, **options):
        recipient = (options["to"] or "").strip()
        if not recipient or "@" not in recipient:
            raise CommandError("A valid --to email address is required.")
        sent = send_mail(
            subject="CampusPrep Brevo HTTPS Smoke Test",
            message="This is a controlled CampusPrep Brevo HTTPS transactional email smoke test.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        self.stdout.write(self.style.SUCCESS(f"Test email accepted (count={sent}, recipient={recipient})."))
