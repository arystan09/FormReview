"""Offline final-study accounting. No live dispatch or credentials are accepted here."""

import json
import subprocess
from pathlib import Path
from typing import Any

from evaluation.dataset import load_dataset, load_json, sha256, validate_split
from evaluation.report import ROOT, frozen_config
from evaluation.scoring import Outcome, score
from extraction.config import digest
from extraction.providers.baseline import extract
from extraction.schemas import ExtractionOutput

CONFIGS = ("source-first-v1", "entity-check-v1")


def inputs() -> tuple[Any, Any, dict[str, Any]]:
    dev = load_dataset(ROOT / "datasets/dev/manifest.json")
    heldout = load_dataset(ROOT / "datasets/test/manifest.json")
    validate_split(dev, heldout)
    freeze = load_json(ROOT / "datasets/prompt-configs.v1.json")
    if freeze["selected_from_dev_hash"] != dev.dataset_hash:
        raise ValueError("dev_selection_changed")
    for name in CONFIGS:
        config = freeze["configs"][name]["live"]
        if digest(config["executable"]) != config["config_hash"]:
            raise ValueError("config_hash_mismatch")
    return dev, heldout, freeze


def provenance() -> dict[str, Any]:
    paths = ["datasets/configs.v1.json", "datasets/prompt-configs.v1.json", "uv.lock"]
    paths += [
        str(p.relative_to(ROOT))
        for directory in (
            "evaluation",
            "extraction",
            "documents",
            "reviews",
            "accounts",
            "operations",
            "formreview",
            "config",
        )
        for p in sorted((ROOT / directory).rglob("*.py"))
    ]
    hashes = {path: sha256(ROOT / path) for path in paths}
    return {
        "base_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "working_tree_hash": digest(hashes),
        "file_hashes": hashes,
        "notice": (
            "Revision is the base commit; file hashes identify the actual evaluated working tree."
        ),
    }


def prepare() -> dict[str, Any]:
    dev, heldout, freeze = inputs()
    baseline = frozen_config("baseline")
    # Freeze and validate inputs before producing any held-out output.
    attribution = provenance()
    raw = []
    outcomes = {}
    for doc in heldout.manifest.documents:
        output = ExtractionOutput.model_validate(
            extract(heldout.pages[doc.id], baseline["executable"]["settings"])
        )
        raw.append(
            {
                "id": doc.id,
                "mode": "baseline",
                "state": "complete",
                "canonical_sha256": doc.canonical_sha256,
                "output": output.model_dump(),
            }
        )
        outcomes[doc.id] = Outcome("complete", output, mode="baseline")
    scheduled = []
    # Alternate which config leads each document/repetition pair. No allowance is allocated here.
    for repetition in (1, 2):
        for index, doc in enumerate(heldout.manifest.documents):
            order = CONFIGS if (index + repetition) % 2 else tuple(reversed(CONFIGS))
            for name in order:
                scheduled.append(
                    {
                        "id": doc.id,
                        "family": doc.family,
                        "repetition": repetition,
                        "config_id": name,
                        "config_hash": freeze["configs"][name]["live"]["config_hash"],
                        "canonical_sha256": doc.canonical_sha256,
                        "planned_mode": "live",
                        "actual_mode": None,
                        "state": "unattempted",
                        "output": None,
                        "provider_request_id": None,
                        "duration_ms": None,
                        "input_tokens": None,
                        "output_tokens": None,
                        "actual_cost_usd": None,
                        "price_snapshot": None,
                        "reason": "owner_access_price_budget_and_label_review_pending",
                    }
                )
    return {
        "schema_version": "formreview-final-study-v1",
        "status": "incomplete_no_live_requests",
        "dataset_hash": heldout.dataset_hash,
        "dev_dataset_hash": dev.dataset_hash,
        "human_label_review": {"status": "pending", "reviewer": None, "confirmed_at": None},
        "provenance": attribution,
        "configs": {name: freeze["configs"][name]["live"] for name in CONFIGS},
        "baseline": {"config": baseline, "raw": raw, **score(heldout, outcomes)},
        "live": {
            "scheduled": scheduled,
            "counts": {
                "scheduled": 72,
                "attempted": 0,
                "complete": 0,
                "errors": 0,
                "unknown": 0,
                "unattempted": 72,
            },
            "per_config": {
                name: {"scheduled": 36, "attempted": 0, "complete": 0, "unattempted": 36}
                for name in CONFIGS
            },
            "metrics": None,
            "latency_ms": None,
            "actual_cost_usd": None,
            "estimated_cost_usd": None,
            "ranking": None,
        },
        "notice": (
            "Public synthetic, six held-out families, provisional labels. "
            "Baseline is deterministic regex; no live accuracy or ranking. "
            "Manual corrections excluded."
        ),
    }


def audit(report: dict[str, Any]) -> None:
    _, heldout, freeze = inputs()
    if (
        report["schema_version"] != "formreview-final-study-v1"
        or report["dataset_hash"] != heldout.dataset_hash
    ):
        raise ValueError("study_dataset_or_schema_mismatch")
    for path, expected in report["provenance"]["file_hashes"].items():
        candidate = (ROOT / path).resolve()
        if not candidate.is_relative_to(ROOT) or sha256(candidate) != expected:
            raise ValueError("study_implementation_changed")
    if digest(report["provenance"]["file_hashes"]) != report["provenance"]["working_tree_hash"]:
        raise ValueError("study_build_hash_mismatch")
    expected = prepare()
    # This artifact format is deliberately an incomplete offline study, never a live-import path.
    for key in ("configs", "human_label_review", "baseline", "live", "status", "dev_dataset_hash"):
        if report[key] != expected[key]:
            raise ValueError("study_raw_counts_modes_or_scores_mismatch")
    for name in CONFIGS:
        if report["configs"][name] != freeze["configs"][name]["live"]:
            raise ValueError("frozen_live_config_changed")


def write(destination: Path) -> None:
    result = prepare()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
