"""Read mounted secrets without command-line exposure; never accept a hosted model key."""

import os
import sys
from pathlib import Path

if os.environ.get("FORMREVIEW_OPENAI_API_KEY"):
    raise SystemExit("Public host must not contain a model key.")
for variable, name in (
    ("DJANGO_SECRET_KEY", "django_secret_key"),
    ("POSTGRES_PASSWORD", "db_reader_password"),
):
    os.environ[variable] = (Path("/run/secrets") / name).read_text().strip()
if not sys.argv[1:]:
    raise SystemExit("Explicit process command required.")
os.execvp(sys.argv[1], sys.argv[1:])
