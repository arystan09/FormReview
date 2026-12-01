import io
import json
import os
import subprocess
import sys
import time
import uuid
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from documents.models import Job, TextVersion
from documents.services import process_one_job, upload_document
from documents.storage import artifact_path
from extraction.jobs import claim, enqueue, process_extraction_once, publish
from extraction.models import ExtractionJob, ExtractionRun
from reviews.models import ApprovedRecord, ReviewDraft
from tests.support import ROOT, source_case

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


def worker_env(settings):
    db = connection.settings_dict
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "config.settings",
        "POSTGRES_DB": db["NAME"],
        "POSTGRES_HOST": db["HOST"],
        "POSTGRES_PORT": str(db["PORT"]),
        "POSTGRES_USER": db["USER"],
        "POSTGRES_PASSWORD": db["PASSWORD"],
        "FORMREVIEW_PRIVATE_ROOT": str(settings.PRIVATE_ROOT),
    }
    env.pop("FORMREVIEW_OPENAI_API_KEY", None)
    return env


def worker(settings, code):
    return subprocess.run(
        [sys.executable, "-c", "import django; django.setup(); " + code],
        env=worker_env(settings),
        cwd=ROOT,
        capture_output=True,
        timeout=30,
    )


def test_killed_replay_worker_reclaimed_in_independent_process(settings, tmp_path):
    _, member, document = source_case(settings, tmp_path)
    job = enqueue(member, document.id)
    marker = tmp_path / "entered-provider"
    code = """import django; django.setup()
from pathlib import Path
import threading
from extraction.replay import ReplayProvider
from extraction.jobs import process_extraction_once
def block(self, request):
    Path(MARKER).touch()
    threading.Event().wait(60)
ReplayProvider.extract = block
process_extraction_once()
""".replace("MARKER", repr(str(marker)))
    process = subprocess.Popen(
        [sys.executable, "-c", code],
        env=worker_env(settings),
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + 10
        while not marker.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert marker.exists() and process.poll() is None
        job.refresh_from_db()
        assert job.attempts == 1 and job.heartbeat_at is not None
        first_heartbeat = job.heartbeat_at
        deadline = time.monotonic() + 8
        while job.heartbeat_at == first_heartbeat and time.monotonic() < deadline:
            time.sleep(0.05)
            job.refresh_from_db()
        assert job.heartbeat_at > first_heartbeat
    finally:
        process.kill()
        process.wait(timeout=5)
    ExtractionJob.objects.filter(pk=job.pk).update(
        lease_until=timezone.now() - timedelta(seconds=1)
    )
    result = worker(
        settings,
        "from extraction.jobs import process_extraction_once; assert process_extraction_once()",
    )
    assert result.returncode == 0, result.stderr.decode()
    job.refresh_from_db()
    assert job.status == "succeeded" and job.attempts == 2
    assert job.run.mode == "replay" and ExtractionRun.objects.count() == 1
    assert not ReviewDraft.objects.exists() and not ApprovedRecord.objects.exists()


def test_expired_and_old_generations_cannot_publish(settings, tmp_path):
    _, member, document = source_case(settings, tmp_path)
    job = enqueue(member, document.id)
    first = claim()
    ExtractionJob.objects.filter(pk=job.pk).update(
        lease_until=timezone.now() - timedelta(seconds=1)
    )
    assert not publish(first, "{}")
    second = claim()
    assert second.attempts == 2
    assert not publish(first, "{}")
    assert not ExtractionRun.objects.exists()
    ExtractionJob.objects.filter(pk=job.pk).update(
        lease_until=timezone.now() - timedelta(seconds=1)
    )
    assert process_extraction_once()
    job.refresh_from_db()
    assert job.status == "failed" and job.attempts == 2
    assert not publish(second, "{}")
    assert not ExtractionRun.objects.exists()
    with pytest.raises(DatabaseError), transaction.atomic():
        ExtractionJob.objects.filter(pk=job.pk).update(status="queued", attempts=0)


def test_baseline_job_input_immutable_and_no_approval(settings, tmp_path):
    _, member, document = source_case(settings, tmp_path)
    job = enqueue(member, document.id, "baseline")
    with pytest.raises(DatabaseError), transaction.atomic():
        ExtractionJob.objects.filter(pk=job.pk).update(request_hash="f" * 64)
    assert process_extraction_once()
    job.refresh_from_db()
    assert job.run.mode == "baseline" and job.run.status == "validated"
    assert not ReviewDraft.objects.exists() and not ApprovedRecord.objects.exists()
    assert json.dumps(job.run.output).find("approved") == -1


def test_parser_expired_attempt_cannot_publish(settings, tmp_path, monkeypatch):
    _, member, _ = source_case(settings, tmp_path)
    document = upload_document(member, "late.txt", io.BytesIO(b"Synthetic late source"))
    from documents.parser import parse_original

    def expire(*args):
        parsed = parse_original(*args)
        Job.objects.filter(document=document).update(
            lease_until=timezone.now() - timedelta(seconds=1)
        )
        return parsed

    monkeypatch.setattr("documents.services.parse_original", expire)
    assert process_one_job()
    assert not TextVersion.objects.filter(document=document).exists()


def test_cleanup_dry_run_references_symlinks_and_grace(settings, tmp_path):
    _, member, document = source_case(settings, tmp_path)
    original = artifact_path(member.workspace_id, document.id)
    old = original.parent / str(uuid.uuid4())
    old.write_bytes(b"orphan synthetic bytes")
    recent = original.parent / str(uuid.uuid4())
    recent.write_bytes(b"in progress")
    symlink = original.parent / str(uuid.uuid4())
    symlink.symlink_to(old)
    for path in (old, original):
        os.utime(path, (time.time() - 172800,) * 2)
    output = io.StringIO()
    call_command("cleanup_artifacts", stdout=output)
    assert output.getvalue().strip() == "Dry-run eligible: 1"
    assert old.exists()
    call_command("cleanup_artifacts", apply=True, stdout=io.StringIO())
    assert not old.exists() and recent.exists() and original.exists() and symlink.is_symlink()
