import copy
from unittest.mock import patch

import pytest

from evaluation.comparison import COMPATIBILITY, compare
from evaluation.report import run
from extraction.replay import ReplayProvider

pytestmark = pytest.mark.unit


@pytest.fixture
def reports(dev_dataset):
    return run(dev_dataset, "replay", "source-first-v1"), run(
        dev_dataset, "replay", "entity-check-v1"
    )


def test_configs_reach_actual_request_and_comparison(dev_dataset):
    original = ReplayProvider.extract
    captured = []

    def capture(self, request):
        captured.append(request)
        return original(self, request)

    with patch.object(ReplayProvider, "extract", capture):
        first = run(dev_dataset, "replay", "source-first-v1")
        second = run(dev_dataset, "replay", "entity-check-v1")
    assert all(r["config"] == first["executable_config"] for r in captured[:30])
    assert all(r["config"] == second["executable_config"] for r in captured[30:])
    assert first["config_hash"] != second["config_hash"]
    result = compare(first, second)
    assert result["diff"]["prompt"] and result["mode"] == "replay"
    assert result["counts"]["left"]["scheduled"] == 30
    assert first["usage"]["input_tokens"] is None
    assert first["metrics"] == second["metrics"]  # Authored output is not prompt performance.


@pytest.mark.parametrize("key", COMPATIBILITY)
def test_incompatible_versions_rejected(reports, key):
    first, second = reports
    second[key] = "different"
    with pytest.raises(ValueError, match="incompatible"):
        compare(first, second)


def test_no_cross_mode_leaderboard_and_zero_denominator(reports):
    first, second = reports
    second["provider"] = "live"
    with pytest.raises(ValueError, match="different_modes"):
        compare(first, second)
    second["provider"] = "replay"
    for report in (first, second):
        report["metrics"]["empty"] = {"correct": 0, "total": 0, "rate": None}
    assert compare(first, second)["metrics"]["empty"]["rate_delta"] is None
    changed = copy.deepcopy(second)
    changed["executable_config"]["prompt_text"] += "hidden change"
    with pytest.raises(ValueError, match="executed_config"):
        compare(first, changed)


@pytest.mark.parametrize(
    "mutation,code",
    [
        ("scheduled", "invalid_scheduled_accounting"),
        ("negative", "invalid_scheduled_accounting"),
        ("duplicate_case", "invalid_scheduled_cases"),
        ("different_case", "different_scheduled_population"),
        ("metrics", "different_metrics"),
        ("denominator", "different_metric_denominators"),
        ("numerator", "invalid_metric_counts"),
        ("rate", "invalid_metric_rate"),
    ],
)
def test_forged_accounting_rejected(reports, mutation, code):
    first, second = reports
    metric = second["metrics"]["all_five_correctness"]
    if mutation == "scheduled":
        second["counts"]["complete"] += 1
    elif mutation == "negative":
        second["counts"]["complete"] = -1
    elif mutation == "duplicate_case":
        second["cases"][-1]["id"] = second["cases"][0]["id"]
    elif mutation == "different_case":
        second["cases"][-1]["id"] = "foreign-case"
    elif mutation == "metrics":
        second["metrics"].pop("missing_handling")
    elif mutation == "denominator":
        metric["total"] += 1
    elif mutation == "numerator":
        metric["correct"] = -1
    elif mutation == "rate":
        metric["rate"] = 1
    with pytest.raises(ValueError, match=code):
        compare(first, second)


def test_frozen_live_variants_propagate_exact_prompt_without_network():
    from pathlib import Path

    from documents.models import TextVersion
    from documents.parser import NORMALIZATION_VERSION, canonical_hash
    from evaluation.dataset import load_json
    from extraction.config import digest
    from extraction.models import ExtractionConfig
    from extraction.providers.openai import payload

    frozen = load_json(Path("datasets/prompt-configs.v1.json"))
    text = TextVersion(
        pages=["Synthetic unlabeled source"],
        canonical_sha256=canonical_hash(["Synthetic unlabeled source"]),
        parser_version="utf8-v1",
        normalization_version=NORMALIZATION_VERSION,
    )
    for item in frozen["configs"].values():
        selected = item["live"]
        assert digest(selected["executable"]) == selected["config_hash"]
        config = ExtractionConfig(**selected["executable"], config_hash=selected["config_hash"])
        wire = payload(config, text)
        assert wire["instructions"] == config.prompt_text
        assert wire["model"] == config.model
        assert wire["text"]["format"]["schema"] == config.response_schema
        assert set(wire) == {
            "model",
            "instructions",
            "input",
            "text",
            "max_output_tokens",
            "reasoning",
            "store",
        }


def test_baseline_comparison_has_no_executable_prompt(dev_dataset):
    report = run(dev_dataset, "baseline")
    result = compare(report, copy.deepcopy(report))
    assert result["mode"] == "baseline" and result["diff"]["prompt"] is None
    assert result["diff"]["model"] == ["labelled-lines-v1", "labelled-lines-v1"]
    assert result["metrics"]["present_field_accuracy"]["rate_delta"] == 0
