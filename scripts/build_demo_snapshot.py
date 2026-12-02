"""Rebuild only the bundled synthetic replay evidence; never create approved records."""

import hashlib
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from documents.models import TextVersion  # noqa: E402
from documents.parser import NORMALIZATION_VERSION, parse_original  # noqa: E402
from extraction.config import DEFAULT_PROMPT, digest, executable_config  # noqa: E402
from extraction.evidence import EVIDENCE_VERSION, anchor  # noqa: E402
from extraction.models import ExtractionConfig  # noqa: E402
from extraction.normalization import NORMALIZER_VERSION  # noqa: E402
from extraction.providers import build_request, request_hash  # noqa: E402
from extraction.replay import ReplayProvider  # noqa: E402
from extraction.schemas import SCHEMA_VERSION, ExtractionOutput  # noqa: E402

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    path = root / "deploy/demo/alder-replay.json"
    snapshot = json.loads(path.read_text())
    source = root / "datasets/dev/01_complete.txt"
    raw_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    parsed = parse_original(source, "txt", raw_hash)
    config = ExtractionConfig(
        prompt_text=DEFAULT_PROMPT,
        model="synthetic-replay-v1",
        settings={"max_output_tokens": 3000, "timeout_seconds": 30, "temperature": 0},
        response_schema=ExtractionOutput.model_json_schema(),
        schema_version=SCHEMA_VERSION,
        normalizer_version=NORMALIZER_VERSION,
        evidence_version=EVIDENCE_VERSION,
    )
    config.config_hash = digest(executable_config(config))
    text = TextVersion(
        pages=parsed.pages,
        canonical_sha256=parsed.canonical_sha256,
        parser_version=parsed.parser_version,
        normalization_version=NORMALIZATION_VERSION,
    )
    request = build_request(config, text)
    fixture, output = ReplayProvider().extract(request)
    fields = ExtractionOutput.model_validate_json(output).model_dump()
    for result in fields.values():
        for candidate in result["candidates"]:
            candidate["evidence"] = asdict(
                anchor(parsed.pages, candidate["page"], candidate["quote"], candidate["value_text"])
            )
    snapshot.update(
        pages=parsed.pages,
        raw_sha256=raw_hash,
        canonical_sha256=parsed.canonical_sha256,
        fields=fields,
        config=executable_config(config),
        config_hash=config.config_hash,
        request_hash=request_hash(request),
        fixture_id=fixture,
        parser_version=parsed.parser_version,
        source_normalization_version=NORMALIZATION_VERSION,
    )
    path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n")
    manifest_path = path.with_name("manifest.json")
    manifest = json.loads(manifest_path.read_text())
    manifest["snapshots"][0]["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print("Rebuilt synthetic replay evidence; authored history unchanged; no approval created.")
