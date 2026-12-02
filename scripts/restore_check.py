"""Verify a trusted encrypted backup in explicit never-existing disposable destinations."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from operations.recovery import restore_check  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path, required=True)
    parser.add_argument(
        "--identity", type=Path, required=True, help="Private age identity file; never print it"
    )
    parser.add_argument(
        "--database", required=True, help="New test_formreview_restore_* database only"
    )
    parser.add_argument("--artifacts", type=Path, required=True, help="Must not exist")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--confirm-disposable-trusted-backup", action="store_true", required=True)
    args = parser.parse_args()
    try:
        if args.report.exists():
            raise ValueError
        result = restore_check(args.backup, args.identity, args.database, args.artifacts)
        with args.report.open("x") as handle:
            json.dump(result, handle, indent=2)
    except Exception:
        raise SystemExit(
            "Restore verification failed; no existing destination replaced; no contents logged."
        ) from None
    print("Fresh restore verified. Disposable destination retained; no live restore performed.")
