import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import DatabaseError, close_old_connections

from documents.services import process_one_job
from extraction.jobs import process_extraction_once
from extraction.live import process_live_once


class Command(BaseCommand):
    help = "Process queued parsing and extractions outside HTTP. --once drains work."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--once", action="store_true")

    def handle(self, *args: object, **options: object) -> None:
        if settings.PUBLIC_DEMO:
            raise CommandError("Public demo workers are disabled; no jobs or paid requests run.")
        while True:
            close_old_connections()
            try:
                processed = process_one_job()
                processed = process_extraction_once() or processed
                processed = process_live_once() or processed
            except DatabaseError:
                raise CommandError(
                    "Database operation failed. Parse jobs use leases; submitted live attempts "
                    "require owner reconciliation and are never retried."
                ) from None
            if not processed:
                if options["once"]:
                    return
                time.sleep(1)
