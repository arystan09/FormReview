"""Allowlisted operational JSON only; never format arbitrary messages or exceptions."""

import json
import logging
from typing import Any

PHASES = frozenset(
    {
        "queue",
        "parse",
        "provider",
        "review_save",
        "review_elapsed",
        "approval",
        "evidence",
        "failure",
    }
)
MODES = frozenset({"parse", "replay", "baseline", "live", "human"})
STATUSES = frozenset(
    {
        "success",
        "error",
        "unknown",
        "present",
        "missing",
        "ambiguous",
        "quote_missing",
        "duplicate_quote",
        "duplicate_value_in_quote",
        "wrong_page",
        "value_not_in_quote",
        "unresolved_terms",
        "out_of_range_terms",
        "invalid_email",
        "other_flag",
    }
)

ERRORS = frozenset(
    {
        "parser_timeout",
        "parser_resource_limit",
        "invalid_utf8",
        "malformed_pdf",
        "encrypted_pdf",
        "no_text_page",
        "too_many_pages",
        "too_many_characters",
        "empty_document",
        "original_hash_mismatch",
        "artifact_unavailable",
        "worker_interrupted",
        "no_synthetic_replay_fixture",
        "invalid_provider_output",
        "refusal",
        "truncated",
        "rate_limited",
        "provider_rejected",
        "unknown_outcome",
        "dispatch_outcome_indeterminate",
        "worker_key_or_policy_unavailable",
        "other_error",
    }
)
STATUSES = STATUSES | ERRORS


def safe_event(data: object) -> dict[str, Any]:
    if not isinstance(data, dict):
        return {"event": "redacted"}
    if any(type(data.get(key)) is not str for key in ("phase", "mode", "status")):
        return {"event": "redacted"}
    if (
        data.get("phase") not in PHASES
        or data.get("mode") not in MODES
        or data.get("status") not in STATUSES
    ):
        return {"event": "redacted"}
    result = {key: data[key] for key in ("phase", "mode", "status")}
    elapsed = data.get("duration_ms")
    if (
        isinstance(elapsed, (float, int))
        and not isinstance(elapsed, bool)
        and 0 <= elapsed <= 86400000
    ):
        result["duration_ms"] = round(elapsed, 3)
    return result


class SafeJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(safe_event(getattr(record, "measurement", None)), sort_keys=True)
