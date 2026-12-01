import logging
import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from django.conf import settings
from django.db import DatabaseError, transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.http import require_GET

from operations.logging import ERRORS, safe_event
from operations.models import Metric

BUCKETS_MS = (1, 5, 10, 25, 50, 100, 300, 500, 1000, 5000, 30000, 86400000)
P = ParamSpec("P")
R = TypeVar("R")


def observe(phase: str, mode: str, status: str, duration_ms: float | None) -> None:
    data = safe_event(dict(phase=phase, mode=mode, status=status, duration_ms=duration_ms))
    if "phase" not in data:
        return

    def committed() -> None:
        logging.getLogger("formreview.operations").info("", extra={"measurement": data})
        try:
            with transaction.atomic():
                metric, _ = Metric.objects.get_or_create(phase=phase, mode=mode, status=status)
                metric = Metric.objects.select_for_update().get(pk=metric.pk)
                metric.count += 1
                known = "duration_ms" in data
                metric.duration_count += int(known)
                metric.total_ms += data.get("duration_ms", 0)
                counts = metric.buckets or [0] * len(BUCKETS_MS)
                metric.buckets = [
                    n + int(known and data["duration_ms"] <= bound)
                    for n, bound in zip(counts, BUCKETS_MS, strict=True)
                ]
                metric.save()
        except DatabaseError:
            # Telemetry cannot roll back a successful human approval or trigger provider retry.
            return

    transaction.on_commit(committed)


def measured(phase: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    def decorate(function: Callable[P, R]) -> Callable[P, R]:
        @wraps(function)
        def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
            started = time.perf_counter()
            status = "success"
            try:
                return function(*args, **kwargs)
            except Exception:
                status = "error"
                raise
            finally:
                observe(phase, "human", status, (time.perf_counter() - started) * 1000)

        return wrapped

    return decorate


@require_GET
def metrics(request: HttpRequest) -> HttpResponse:
    if (
        settings.PUBLIC_DEMO
        or not request.user.is_authenticated
        or not request.user.is_active
        or not request.user.is_staff
    ):
        return JsonResponse({"error": "operator_session_required"}, status=403)
    from extraction.models import LiveAllowance, LiveAttempt

    policy = LiveAllowance.objects.filter(pk=1).first()
    response = JsonResponse(
        {
            "schema_version": "private-metrics-v1",
            "bucket_upper_bounds_ms": BUCKETS_MS,
            "series": list(
                Metric.objects.order_by("phase", "mode", "status").values(
                    "phase", "mode", "status", "count", "duration_count", "total_ms", "buckets"
                )
            ),
            "allowance": {
                "consumed": policy.consumed if policy else 0,
                "limit": policy.request_limit if policy else 0,
                "indeterminate": LiveAttempt.objects.filter(status="unknown").count(),
            },
            "notice": (
                "Best-effort installation aggregates; no document/workspace labels. "
                "Not an exactly-once billing ledger."
            ),
        }
    )
    response["Cache-Control"] = "no-store"
    return response


def failure(mode: str, error: str) -> None:
    if error:
        observe("failure", mode, error if error in ERRORS else "other_error", None)
