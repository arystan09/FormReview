"""Explicit private operator bootstrap; not the public entrypoint."""

import os
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import sql

if __name__ == "__main__":
    if sys.argv[1:] != ["--initialize-private-database"]:
        raise SystemExit("Explicit --initialize-private-database required.")
    if os.environ.get("FORMREVIEW_OPENAI_API_KEY"):
        raise SystemExit("Remove model credentials before bootstrap.")
    secrets = Path("/run/secrets")
    os.environ["POSTGRES_USER"] = "formreview_owner"
    os.environ["POSTGRES_PASSWORD"] = (secrets / "db_owner_password").read_text().strip()
    os.environ["DJANGO_SECRET_KEY"] = (secrets / "django_secret_key").read_text().strip()
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
    with psycopg.connect(
        dbname=os.environ["POSTGRES_DB"],
        host=os.environ["POSTGRES_HOST"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    ) as conn:
        if not conn.execute("SELECT 1 FROM pg_roles WHERE rolname='formreview_reader'").fetchone():
            conn.execute("CREATE ROLE formreview_reader LOGIN")
        conn.execute(
            sql.SQL("ALTER ROLE formreview_reader PASSWORD {}").format(
                sql.Literal((secrets / "db_reader_password").read_text().strip())
            )
        )
        conn.execute("GRANT CONNECT ON DATABASE formreview TO formreview_reader")
        conn.execute("GRANT USAGE ON SCHEMA public TO formreview_reader")
        conn.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO formreview_reader")
        conn.execute(
            "ALTER DEFAULT PRIVILEGES FOR ROLE formreview_owner IN SCHEMA public "
            "GRANT SELECT ON TABLES TO formreview_reader"
        )
    print("Private schema initialized; reader has SELECT access. No domain records created.")
