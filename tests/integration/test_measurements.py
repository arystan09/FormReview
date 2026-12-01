import json
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.db import DatabaseError, transaction
from django.test import Client
from django.utils import timezone

from documents.models import Job
from extraction.jobs import enqueue, process_extraction_once
from operations.metrics import BUCKETS_MS, observe
from operations.models import Metric
from tests.support import source_case

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


def test_private_bounded_metrics_and_unknown_duration(settings, tmp_path):
    client, member, _ = source_case(settings, tmp_path)
    assert Client().get("/metrics").status_code == 403
    assert client.get("/metrics").status_code == 403
    member.user.is_staff = True
    member.user.save()
    observe("provider", "live", "unknown", None)
    for number in range(20):
        observe("provider", "workspace-" + str(number), "error", 1)
    series = Metric.objects.get(phase="provider", mode="live")
    assert series.count == 1 and series.duration_count == 0
    assert series.buckets == [0] * len(BUCKETS_MS)
    response = client.get("/metrics")
    assert response.status_code == 200 and response["Cache-Control"] == "no-store"
    serialized = json.dumps(response.json())
    assert str(member.workspace_id) not in serialized and "workspace-" not in serialized
    assert len(response.json()["series"]) <= 3
    settings.PUBLIC_DEMO = True
    assert client.get("/metrics").status_code == 403


def test_queue_and_execution_are_separate_and_replay_has_no_usage(settings, tmp_path):
    client, member, document = source_case(settings, tmp_path)
    parse = Job.objects.get(document=document)
    assert parse.parse_duration_ms > 0 and parse.queue_wait_ms >= 0
    job = enqueue(member, document.id)
    # Timestamp injection before first claim; provider timing uses a monotonic clock.
    type(job).objects.filter(pk=job.pk).update(created_at=timezone.now() - timedelta(seconds=10))
    assert process_extraction_once()
    job.refresh_from_db()
    assert job.run.queue_wait_ms >= 10000
    assert 0 <= job.run.provider_duration_ms < 10000
    assert job.run.input_tokens is None and job.run.usage_cost_usd is None
    response = client.get(f"/api/v1/extractions/{job.run_id}")
    assert response.json()["input_tokens"] is None
    assert response.json()["mode"] == "replay"
    assert not Metric.objects.filter(mode="live").exists()


def test_rollback_drops_success_metrics_and_telemetry_failure_does_not_raise():
    with pytest.raises(ValueError), transaction.atomic():
        observe("approval", "human", "success", 12)
        raise ValueError("synthetic rollback")
    assert not Metric.objects.exists()
    with patch("operations.models.Metric.objects.get_or_create", side_effect=DatabaseError):
        observe("approval", "human", "success", 12)
    assert not Metric.objects.exists()


def test_safe_failure_codes_do_not_admit_private_labels():
    from operations.metrics import failure

    failure("replay", "no_synthetic_replay_fixture")
    failure("live", "private@example.test")
    failure("live", "")
    assert set(Metric.objects.values_list("status", flat=True)) == {
        "no_synthetic_replay_fixture",
        "other_error",
    }


def test_failed_local_output_has_real_duration_no_usage(settings, tmp_path, monkeypatch):
    from extraction.replay import ReplayProvider

    _, member, document = source_case(settings, tmp_path)
    job = enqueue(member, document.id)
    monkeypatch.setattr(ReplayProvider, "extract", lambda *args: ("synthetic", "{}"))
    assert process_extraction_once()
    job.refresh_from_db()
    assert job.run.status == "invalid_output" and job.run.provider_duration_ms >= 0
    assert Metric.objects.filter(phase="failure", status="invalid_provider_output").exists()
    assert job.run.input_tokens is None and job.run.usage_cost_usd is None


def test_metric_concurrent_increments_have_no_lost_counts():
    from concurrent.futures import ThreadPoolExecutor

    from django.db import close_old_connections

    def record(_):
        close_old_connections()
        try:
            observe("approval", "human", "success", 12)
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(record, range(20)))
    result = Metric.objects.get(phase="approval")
    assert result.count == result.duration_count == 20
    assert result.total_ms == 240


@pytest.mark.parametrize("condition", ["renew", "expired", "lifetime", "database_error"])
def test_heartbeat_does_not_extend_expired_or_unbounded_work(
    settings, tmp_path, monkeypatch, condition
):
    import io
    import time
    import uuid

    from documents.leases import heartbeat
    from documents.services import upload_document

    _, member, _ = source_case(settings, tmp_path)
    document = upload_document(member, "heartbeat.txt", io.BytesIO(b"Synthetic heartbeat source"))
    token = uuid.uuid4()
    deadline = timezone.now() + timedelta(seconds=-1 if condition == "expired" else 30)
    Job.objects.filter(document=document).update(
        status="running", attempts=1, lease_token=token, lease_until=deadline
    )
    job = Job.objects.get(document=document)
    monkeypatch.setattr("documents.leases.HEARTBEAT_SECONDS", 0.01)
    if condition == "lifetime":
        monkeypatch.setattr("documents.leases.MAX_RENEWAL_SECONDS", 0)
    if condition == "database_error":
        with patch.object(Job.objects, "filter", side_effect=DatabaseError):
            with heartbeat(Job, job.pk, token):
                time.sleep(0.06)
    else:
        with heartbeat(Job, job.pk, token):
            time.sleep(0.06)
    job.refresh_from_db()
    if condition == "renew":
        assert job.lease_until > deadline and job.heartbeat_at is not None
    else:
        assert job.lease_until == deadline


def test_review_elapsed_includes_idle_once_per_record(settings, tmp_path):
    import uuid

    from extraction.config import digest
    from reviews.approval import approve
    from reviews.services import save_decisions
    from tests.support import decisions_for, draft_case

    client, member, _, draft = draft_case(settings, tmp_path)
    draft = save_decisions(member, draft.id, 1, decisions_for(draft))
    key = uuid.uuid4()
    receipt = approve(member, draft.id, draft.revision, digest(draft.decisions), key, True)
    assert (
        approve(member, draft.id, draft.revision, digest(draft.decisions), key, True).id
        == receipt.id
    )
    metric = Metric.objects.get(phase="review_elapsed")
    assert metric.count == 1 and metric.duration_count == 1
    export = client.get(f"/records/{receipt.record_id}/export").json()
    assert export["review_elapsed_ms"] >= 0
