"""Prepare/audit offline held-out baseline and 72 unattempted live slots. No paid calls."""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from evaluation.dataset import load_json  # noqa: E402
from evaluation.study import audit, write  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--audit", type=Path)
    args = parser.parse_args()
    if args.audit:
        audit(load_json(args.audit))
        print("Verified raw baseline scores, hashes and 72 unattempted live slots. No live result.")
    else:
        write(args.output)
        print("Offline study saved: baseline 18 complete; live 0/72 attempted; review pending.")
