"""Conservative orphan cleanup, serialized with upload publication."""

import stat
import time
import uuid
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandParser
from django.db import connection, transaction

from documents.models import Document


class Command(BaseCommand):
    help = "Count unreferenced UUID originals older than 24h; dry-run unless --apply."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args: object, **options: object) -> None:
        eligible = 0
        root = Path(settings.PRIVATE_ROOT)
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_xact_lock(7007001)")
            if root.exists() and not root.is_symlink():
                for folder in root.iterdir():
                    if folder.is_symlink() or not folder.is_dir():
                        continue
                    try:
                        workspace_id = uuid.UUID(folder.name)
                    except ValueError:
                        continue
                    for path in folder.iterdir():
                        try:
                            document_id = uuid.UUID(path.name)
                            info = path.lstat()
                        except (ValueError, FileNotFoundError):
                            continue
                        if (
                            not stat.S_ISREG(info.st_mode)
                            or info.st_mtime > time.time() - 86400
                            or Document.objects.filter(pk=document_id).exists()
                        ):
                            continue
                        # Only canonical UUID directory/file names produced by storage.
                        if folder.name != str(workspace_id) or path.name != str(document_id):
                            continue
                        eligible += 1
                        if options["apply"]:
                            path.unlink()
        self.stdout.write(f"{'Removed' if options['apply'] else 'Dry-run eligible'}: {eligible}")
