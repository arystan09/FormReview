"""Durable local extraction. Only the current, unexpired attempt may publish a run."""

import json
import time
import uuid
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import Membership
from documents.leases import LEASE_SECONDS, heartbeat
from documents.models import Document, TextVersion
from extraction.config import baseline_config, replay_config
from extraction.models import ExtractionConfig, ExtractionJob
from extraction.providers import build_request, request_hash
from extraction.providers.baseline import extract
from extraction.replay import ReplayProvider
from extraction.services import ReplayConflict, persist_result, reviewer_for_document
from operations.metrics import failure, observe


@transaction.atomic
def enqueue(
    membership: Membership,
    document_id: uuid.UUID,
    mode: str = "replay",
    config: ExtractionConfig | None = None,
) -> ExtractionJob:
    if mode not in {"replay", "baseline"}:
        raise ReplayConflict("local_mode_required")
    document = Document.objects.select_for_update().get(
        pk=document_id, workspace_id=membership.workspace_id
    )
    reviewer_for_document(membership, document)
    text = TextVersion.objects.filter(document=document).first()
    if text is None:
        raise ReplayConflict("canonical_source_required")
    config = config or (replay_config() if mode == "replay" else baseline_config())
    if config.model != {"replay": "synthetic-replay-v1", "baseline": "labelled-lines-v1"}[mode]:
        raise ReplayConflict("local_config_mode_mismatch")
    return ExtractionJob.objects.create(
        text_version=text,
        config=config,
        mode=mode,
        request_hash=request_hash(build_request(config, text)),
    )


def claim() -> ExtractionJob | None:
    now = timezone.now()
    with transaction.atomic():
        job = (
            ExtractionJob.objects.select_for_update(skip_locked=True)
            .filter(Q(status="queued") | Q(status="running", lease_until__lte=now))
            .order_by("created_at")
            .first()
        )
        if job is None:
            return None
        if job.attempts >= 2:
            job.status = "failed"
            job.error_code = "worker_interrupted"
            job.lease_token = None
            job.lease_until = None
        else:
            waiting_since = job.created_at if job.attempts == 0 else job.lease_until
            job.queue_wait_ms = max(0, (now - (waiting_since or now)).total_seconds() * 1000)
            job.status = "running"
            job.attempts += 1
            job.lease_token = uuid.uuid4()
            job.heartbeat_at = now
            job.lease_until = now + timedelta(seconds=LEASE_SECONDS)
        job.save()
        if job.status == "failed":
            failure(job.mode, job.error_code)
        return job


@transaction.atomic
def publish(
    job: ExtractionJob,
    response: str,
    fixture: str = "",
    error: str = "",
    duration_ms: float | None = None,
) -> bool:
    current = ExtractionJob.objects.select_for_update().get(pk=job.pk)
    if (
        current.status != "running"
        or current.lease_token != job.lease_token
        or current.attempts != job.attempts
        or current.lease_until is None
        or current.lease_until <= timezone.now()
    ):
        return False
    current.run = persist_result(
        current.text_version,
        current.config,
        current.mode,
        current.request_hash,
        response,
        fixture,
        provider_error=error,
        queue_wait_ms=current.queue_wait_ms,
        provider_duration_ms=duration_ms,
    )
    current.status = "succeeded" if current.run.status == "validated" else "failed"
    current.error_code = current.run.error_code
    current.lease_token = None
    current.lease_until = None
    current.save()
    failure(current.mode, current.error_code)
    observe("queue", current.mode, "success", current.queue_wait_ms or 0)
    if duration_ms is not None:
        observe(
            "provider",
            current.mode,
            "success" if current.status == "succeeded" else "error",
            duration_ms,
        )
    return True


def process_extraction_once() -> bool:
    job = claim()
    if job is None:
        return False
    if job.status == "failed":
        return True
    assert job.lease_token is not None
    response, fixture, error = "", "", ""
    with heartbeat(ExtractionJob, job.pk, job.lease_token):
        started = time.perf_counter()
        try:
            request = build_request(job.config, job.text_version)
            if request_hash(request) != job.request_hash:
                raise ValueError("input_hash_mismatch")
            if job.mode == "replay":
                fixture, response = ReplayProvider().extract(request)
            else:
                response = json.dumps(
                    extract(request["source"]["pages"], request["config"]["settings"])
                )
        except (ValueError, TypeError, KeyError) as failure:
            safe_errors = {
                "no_synthetic_replay_fixture",
                "baseline_too_many_candidates",
                "input_hash_mismatch",
                "canonical_hash_mismatch",
                "config_hash_mismatch",
            }
            error = str(failure) if str(failure) in safe_errors else "local_extraction_unavailable"
        publish(job, response, fixture, error, (time.perf_counter() - started) * 1000)
    return True
