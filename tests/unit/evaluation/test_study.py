import copy

import pytest

from evaluation.study import CONFIGS, audit, prepare

pytestmark = pytest.mark.unit


@pytest.fixture(scope="module")
def study():
    return prepare()


def test_fair_schedule_and_raw_score_audit(study):
    assert study["baseline"]["counts"]["scheduled"] == 18
    assert study["baseline"]["counts"]["complete"] == 18
    slots = study["live"]["scheduled"]
    assert len(slots) == 72
    assert len({(r["id"], r["config_id"], r["repetition"]) for r in slots}) == 72
    for name in CONFIGS:
        assert sum(r["config_id"] == name for r in slots) == 36
    assert study["live"]["metrics"] is None
    assert study["live"]["actual_cost_usd"] is None
    assert study["human_label_review"]["status"] == "pending"
    audit(study)


@pytest.mark.parametrize("change", ["mode", "count", "score", "config", "raw", "label_review"])
def test_rejects_fabricated_modes_counts_results_and_reviews(study, change):
    damaged = copy.deepcopy(study)
    if change == "mode":
        damaged["live"]["scheduled"][0]["actual_mode"] = "live"
    elif change == "count":
        damaged["live"]["counts"]["complete"] = 1
    elif change == "score":
        damaged["baseline"]["metrics"]["all_five_correctness"]["correct"] = 99
    elif change == "config":
        damaged["configs"][CONFIGS[0]]["executable"]["prompt_text"] = "changed after test"
    elif change == "raw":
        damaged["baseline"]["raw"][0]["output"]["supplier_name"]["status"] = "fabricated"
    else:
        damaged["human_label_review"]["status"] = "reviewed"
    with pytest.raises(ValueError):
        audit(damaged)
