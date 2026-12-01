import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError, CommandParser

from evaluation.comparison import compare
from evaluation.dataset import load_json


class Command(BaseCommand):
    help = "Compare compatible same-mode reports; no provider calls. Writes a new local artifact."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("left", type=Path)
        parser.add_argument("right", type=Path)
        parser.add_argument("--output", type=Path, required=True)

    def handle(self, *args: object, **options: object) -> None:
        try:
            result = compare(
                load_json(Path(str(options["left"]))), load_json(Path(str(options["right"])))
            )
            path = Path(str(options["output"]))
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as handle:
                json.dump(result, handle, indent=2)
                handle.write("\n")
        except (ValueError, KeyError, TypeError, OSError):
            raise CommandError(
                "Incompatible/invalid reports or unavailable output path; no contents logged."
            ) from None
        self.stdout.write(f"Comparison written: {path}")
