"""Anonymous access to an explicit bundled synthetic manifest, never the private DB."""

import hashlib
import json
from pathlib import Path
from typing import Any

from django.conf import settings
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe

ROOT = Path(__file__).resolve().parents[1] / "deploy" / "demo"


def published() -> dict[str, dict[str, Any]]:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    if manifest["schema_version"] != "published-synthetic-v1":
        raise ValueError("unsupported_demo_manifest")
    result = {}
    for entry in manifest["snapshots"]:
        original = ROOT / entry["file"]
        path = original.resolve()
        if not path.is_relative_to(ROOT.resolve()) or original.is_symlink():
            raise ValueError("invalid_demo_path")
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError("demo_hash_mismatch")
        snapshot = json.loads(content)
        if snapshot["synthetic"] is not True or snapshot["mode"] != "replay":
            raise ValueError("unapproved_demo_mode")
        result[entry["slug"]] = snapshot
    return result


@require_safe
def demo(request: HttpRequest, slug: str | None = None) -> HttpResponse:
    snapshots = published()
    if slug is not None and slug not in snapshots:
        raise Http404
    response = render(
        request,
        "formreview/demo.html",
        {
            "snapshots": snapshots.items(),
            "snapshot": snapshots.get(slug) if slug else None,
            "hosted": settings.PUBLIC_DEMO,
        },
    )
    response["Cache-Control"] = "no-store"
    response["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'unsafe-inline'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    )
    return response
