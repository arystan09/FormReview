import hashlib
import json
import re
from pathlib import Path

import pytest

from extraction.config import digest

pytestmark = pytest.mark.unit
ROOT = Path(__file__).resolve().parents[2]


def test_delivered_artifact_hashes_and_no_credential_patterns():
    manifest = json.loads((ROOT / "experiments/artifacts.json").read_text())
    for relative, expected in manifest["sha256"].items():
        path = (ROOT / relative).resolve()
        assert path.is_relative_to(ROOT)
        content = path.read_bytes()
        assert hashlib.sha256(content).hexdigest() == expected
        if path.suffix in {".json", ".md"}:
            assert not re.search(
                rb"sk-[A-Za-z0-9_-]{20,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----", content
            )
            assert not re.search(rb"(?:sessionid|csrftoken)=[A-Za-z0-9]{20,}", content)
    assert manifest["video_duration_seconds"] == 150.0
    assert manifest["publication_status"] == "local_only_not_published"


def test_config_index_and_review_status_are_honest():
    index = json.loads((ROOT / "experiments/configs.json").read_text())
    frozen = ROOT / index["source"]
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == index["source_sha256"]
    for config in index["configs"].values():
        assert digest(config["executable"]) == config["config_hash"]
    review = json.loads((ROOT / "experiments/label-review.json").read_text())
    assert review["status"] == "pending_owner_review"
    assert review["reviewer"] is None and review["confirmed_at"] is None
    assert review["reviewed_case_ids"] == []
