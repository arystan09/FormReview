"""Check actual branch arcs for a documented fixed set of safety-critical modules."""

import argparse
import json
from pathlib import Path

CORE = (
    "documents/parser.py",
    "documents/services.py",
    "documents/leases.py",
    "extraction/schemas.py",
    "extraction/evidence.py",
    "extraction/normalization.py",
    "extraction/services.py",
    "extraction/jobs.py",
    "extraction/live.py",
    "extraction/providers/openai.py",
    "reviews/services.py",
    "reviews/approval.py",
    "evaluation/scoring.py",
    "evaluation/comparison.py",
    "operations/logging.py",
    "operations/metrics.py",
    "operations/usage.py",
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    details = {}
    for name in CORE:
        summary = report["files"][name]["summary"]
        details[name] = {"covered": summary["covered_branches"], "total": summary["num_branches"]}
    covered = sum(item["covered"] for item in details.values())
    total = sum(item["total"] for item in details.values())
    result = {
        "schema_version": "core-branch-coverage-v1",
        "modules": details,
        "covered_branches": covered,
        "total_branches": total,
        "branch_percent": covered / total * 100 if total else None,
        "target_percent": 80,
        "passed": bool(total and covered / total >= 0.8),
        "notice": (
            "Branch arcs only, not the combined line/branch percentage. "
            "Critical tests are mandatory independently."
        ),
    }
    if args.output:
        with args.output.open("x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
            handle.write("\n")
    print(f"Core branch coverage: {covered}/{total} ({result['branch_percent']:.2f}%), target 80%")
    raise SystemExit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
