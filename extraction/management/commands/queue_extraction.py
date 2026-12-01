import uuid

from django.core.management.base import BaseCommand, CommandError, CommandParser

from accounts.models import Membership
from documents.models import Document
from extraction.jobs import enqueue
from extraction.services import ReplayConflict


class Command(BaseCommand):
    help = (
        "Queue a local replay or regex baseline for an existing reviewer membership. No paid calls."
    )

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--membership", type=int, required=True)
        parser.add_argument("--document", required=True)
        parser.add_argument("--mode", choices=["replay", "baseline"], required=True)

    def handle(self, *args: object, **options: object) -> None:
        try:
            member = Membership.objects.get(pk=int(str(options["membership"])))
            job = enqueue(member, uuid.UUID(str(options["document"])), str(options["mode"]))
        except (ValueError, ReplayConflict, Membership.DoesNotExist, Document.DoesNotExist):
            raise CommandError(
                "Valid owned source and active reviewer membership required."
            ) from None
        self.stdout.write(f"Queued local job {job.id}")
