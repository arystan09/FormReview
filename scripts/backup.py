"""Encrypt a consistent DB+referenced-artifact snapshot. Does not transfer it off-VM."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from operations.recovery import backup  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path, required=True)
    parser.add_argument(
        "--recipient", required=True, help="Public age recipient, never a secret key"
    )
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.receipt.exists():
            raise ValueError
        report = backup(args.output, args.artifacts, args.recipient)
        with args.receipt.open("x") as handle:
            json.dump(report, handle, indent=2)
    except Exception:
        raise SystemExit("Backup failed; no contents or credentials logged.") from None
    print("Encrypted backup created; off-VM transfer remains a separate required step.")
