"""Synthetic local HTTP benchmark against a unique disposable PostgreSQL database."""

import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clients", type=int, default=10)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/benchmark-stage8.json")
    options = parser.parse_args()
    if not 1 <= options.clients <= 50:
        parser.error("clients must be between 1 and 50")
    import django

    django.setup()
    import psycopg
    from django.conf import settings
    from psycopg import sql

    database = settings.DATABASES["default"]
    name = "test_formreview_benchmark_" + uuid.uuid4().hex[:12]
    admin = psycopg.connect(
        dbname=database["NAME"],
        host=database["HOST"],
        port=database["PORT"],
        user=database["USER"],
        password=database["PASSWORD"],
        autocommit=True,
    )
    try:
        admin.execute(
            sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(
                sql.Identifier(name)
            )
        )
        with tempfile.TemporaryDirectory(prefix="formreview-benchmark-") as temporary:
            env = {
                **os.environ,
                "POSTGRES_DB": name,
                "FORMREVIEW_PRIVATE_ROOT": temporary,
                "FORMREVIEW_BENCHMARK_CHILD": "1",
                "FORMREVIEW_PUBLIC_DEMO": "0",
                "FORMREVIEW_ENV": "development",
                "DJANGO_ALLOWED_HOSTS": "127.0.0.1,testserver",
            }
            env.pop("FORMREVIEW_OPENAI_API_KEY", None)
            result = subprocess.run(
                [sys.executable, "manage.py", "migrate", "--noinput"],
                cwd=ROOT,
                env=env,
                capture_output=True,
                timeout=60,
            )
            if result.returncode:
                raise RuntimeError("benchmark_migration_failed")
            child = subprocess.run(
                [
                    sys.executable,
                    __file__,
                    "--clients",
                    str(options.clients),
                    "--output",
                    str(options.output.resolve()),
                ],
                cwd=ROOT,
                env=env,
                capture_output=True,
                timeout=120,
            )
            if child.returncode:
                raise RuntimeError("benchmark_child_failed; no private diagnostics logged")
    finally:
        admin.execute(
            sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
        )
        admin.close()
    print(f"Benchmark written: {options.output.resolve()}")


def child() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--clients", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    import django

    django.setup()
    import httpx
    from django.conf import settings
    from django.core.wsgi import get_wsgi_application
    from django.db import connection, connections

    from extraction.config import digest
    from reviews.services import save_decisions
    from tests.support import decisions_for, draft_case

    # Seed outside timing. Only synthetic authored replay; no provider network call.
    cases = []
    with tempfile.TemporaryDirectory(prefix="formreview-seed-") as temporary:
        for index in range(args.clients):
            # The helper's fixed username is unique because each case uses the same user.
            if index == 0:
                client, member, document, draft = draft_case(settings, Path(temporary))
            else:
                from documents.services import process_one_job, upload_document
                from extraction.services import create_draft, run_replay

                with (ROOT / "datasets/dev/01_complete.txt").open("rb") as source:
                    document = upload_document(member, "synthetic.txt", source)
                process_one_job()
                run = run_replay(member, document.id)
                draft = create_draft(member, document.id, run.id, 0)
            draft = save_decisions(member, draft.id, 1, decisions_for(draft))
            cases.append((str(document.id), str(draft.id), draft.revision, digest(draft.decisions)))
        cookies = {key: value.value for key, value in client.cookies.items()}
        with connection.cursor() as cursor:
            cursor.execute("SHOW server_version")
            postgres_version = cursor.fetchone()[0]
        connections.close_all()

        class QuietHandler(WSGIRequestHandler):
            def log_message(self, format: str, *args: object) -> None:
                pass

        class ThreadedServer(ThreadingMixIn, WSGIServer):
            daemon_threads = True

        server = make_server("127.0.0.1", 0, get_wsgi_application(), ThreadedServer, QuietHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        barrier = threading.Barrier(args.clients)

        def request_case(case):
            measurements = []
            with httpx.Client(base_url=base, cookies=cookies, trust_env=False, timeout=20) as http:
                http.get("/health/live")  # Connection warm-up, excluded.
                barrier.wait(timeout=20)
                for _ in range(10):
                    started = time.perf_counter()
                    response = http.get("/api/v1/documents")
                    measurements.append(
                        (
                            "metadata",
                            (time.perf_counter() - started) * 1000,
                            response.status_code == 200,
                        )
                    )
                document, draft, revision, decision_hash = case
                started = time.perf_counter()
                response = http.post(
                    f"/drafts/{draft}/approve",
                    data={
                        "expected_revision": str(revision),
                        "decisions_hash": decision_hash,
                        "idempotency_key": str(uuid.uuid4()),
                        "confirmed": "yes",
                        "csrfmiddlewaretoken": cookies["csrftoken"],
                    },
                    headers={"Referer": base + "/"},
                )
                measurements.append(
                    (
                        "approval",
                        (time.perf_counter() - started) * 1000,
                        response.status_code == 200,
                    )
                )
            return measurements

        try:
            with ThreadPoolExecutor(max_workers=args.clients) as pool:
                samples = [sample for group in pool.map(request_case, cases) for sample in group]
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
        results = {}
        for phase, target in (("metadata", 300), ("approval", 500)):
            selected = [(elapsed, ok) for name, elapsed, ok in samples if name == phase]
            times = sorted(elapsed for elapsed, _ in selected)
            p95 = times[math.ceil(0.95 * len(times)) - 1]
            errors = sum(not ok for _, ok in selected)
            results[phase] = {
                "requests": len(times),
                "errors": errors,
                "median_ms": statistics.median(times),
                "p95_ms": p95,
                "max_ms": max(times),
                "target_ms": target,
                "target_met": p95 < target and errors == 0,
            }
        source_hashes = {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for directory in (
                "accounts",
                "documents",
                "extraction",
                "reviews",
                "operations",
                "config",
            )
            for path in sorted((ROOT / directory).rglob("*.py"))
        }
        source_hashes["scripts/benchmark.py"] = hashlib.sha256(
            Path(__file__).read_bytes()
        ).hexdigest()
        report = {
            "build_hash": hashlib.sha256(
                json.dumps(source_hashes, sort_keys=True).encode()
            ).hexdigest(),
            "source_hashes": source_hashes,
            "dependency_lock_hash": hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest(),
            "schema_version": "local-http-benchmark-v1",
            "clients": args.clients,
            "hardware": {
                "os": platform.platform(),
                "machine": platform.machine(),
                "cpu_count": os.cpu_count(),
                "python": platform.python_version(),
                "postgres": postgres_version,
            },
            "workload": (
                "Threaded local WSGI; 10 owned inbox reads and 1 unique approval per client; "
                "one synthetic workspace; setup/replay/model/queue excluded. "
                "p95 nearest rank includes error responses. "
                "Not production capacity or reviewer dwell time."
            ),
            "results": results,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")


if __name__ == "__main__":
    if os.environ.get("FORMREVIEW_BENCHMARK_CHILD") == "1":
        child()
    else:
        main()
