"""Compare only like-for-like scheduled populations; no cross-mode leaderboard."""

import difflib
import hashlib
from pathlib import Path
from typing import Any

from extraction.config import digest

COMPATIBILITY = (
    "schema_version",
    "dataset_hash",
    "split",
    "parser_hash",
    "parser_version",
    "scorer_version",
    "scorer_hash",
    "validator_version",
    "normalizer_version",
    "normalizer_hash",
    "evidence_version",
    "evidence_hash",
)


def compare(left: dict[str, Any], right: dict[str, Any]) -> dict[str, Any]:
    if left.get("provider") != right.get("provider") or left.get("provider") not in {
        "baseline",
        "replay",
        "live",
    }:
        raise ValueError("different_modes_not_comparable")
    for key in COMPATIBILITY:
        if key not in left or left[key] is None or left[key] != right.get(key):
            raise ValueError("incompatible_" + key)
    for report in (left, right):
        if digest(report.get("executable_config")) != report.get("config_hash"):
            raise ValueError("executed_config_hash_mismatch")
        counts = report["counts"]
        if any(type(n) is not int or n < 0 for n in counts.values()):
            raise ValueError("invalid_scheduled_accounting")
        if (
            len(report["cases"]) != counts["scheduled"]
            or len({case["id"] for case in report["cases"]}) != counts["scheduled"]
        ):
            raise ValueError("invalid_scheduled_cases")
        if counts["scheduled"] != sum(
            counts[name] for name in ("complete", "error", "refused", "unattempted")
        ):
            raise ValueError("invalid_scheduled_accounting")
    if left["counts"]["scheduled"] != right["counts"]["scheduled"]:
        raise ValueError("different_scheduled_population")
    if {case["id"] for case in left["cases"]} != {case["id"] for case in right["cases"]}:
        raise ValueError("different_scheduled_population")
    if set(left["metrics"]) != set(right["metrics"]):
        raise ValueError("different_metrics")
    metrics = {}
    for name, first in left["metrics"].items():
        second = right["metrics"][name]
        if first["total"] != second["total"]:
            raise ValueError("different_metric_denominators")
        for metric in (first, second):
            n, d = metric["correct"], metric["total"]
            if type(n) is not int or type(d) is not int or not 0 <= n <= d:
                raise ValueError("invalid_metric_counts")
            if metric["rate"] != (n / d if d else None):
                raise ValueError("invalid_metric_rate")
        metrics[name] = {
            "left": first,
            "right": second,
            "rate_delta": second["rate"] - first["rate"] if first["total"] else None,
        }
    a, b = left["executable_config"], right["executable_config"]
    for key in ("response_schema", "schema_version", "normalizer_version", "evidence_version"):
        if a[key] != b[key]:
            raise ValueError("incompatible_config_" + key)
    for report in (left, right):
        if any(
            report[key] != report["executable_config"][key]
            for key in ("normalizer_version", "evidence_version")
        ):
            raise ValueError("config_version_attribution_mismatch")
    return {
        "schema_version": "formreview-comparison-v1",
        "comparator_hash": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "mode": left["provider"],
        "compatibility": {key: left[key] for key in COMPATIBILITY},
        "config_hashes": [left["config_hash"], right["config_hash"]],
        "build_hashes": [left["build_hash"], right["build_hash"]],
        "counts": {"left": left["counts"], "right": right["counts"]},
        "diff": {
            "model": [a["model"], b["model"]],
            "settings": [a["settings"], b["settings"]],
            "prompt": None
            if left["provider"] == "baseline"
            else list(
                difflib.unified_diff(
                    a["prompt_text"].splitlines(), b["prompt_text"].splitlines(), lineterm=""
                )
            ),
        },
        "metrics": metrics,
        "notice": (
            "Same-mode diagnostic comparison, not a leaderboard. "
            "Scripted replay cannot establish prompt quality. Human gold review pending."
        ),
    }
