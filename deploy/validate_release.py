"""Fail closed before Compose; print no environment values or secrets."""

import os
import re

for name in ("FORMREVIEW_IMAGE", "POSTGRES_IMAGE", "CADDY_IMAGE"):
    if not re.fullmatch(r"[^\s]+@sha256:[a-f0-9]{64}", os.environ.get(name, "")):
        raise SystemExit(f"{name} requires an immutable sha256 digest.")
domain = os.environ.get("DEMO_DOMAIN", "")
if (
    not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?", domain)
    or "." not in domain
    or domain.endswith(".invalid")
):
    raise SystemExit("An authorized public domain is required.")
if os.environ.get("FORMREVIEW_OPENAI_API_KEY"):
    raise SystemExit("Remove the model key from this host/environment.")
print("Release references and domain syntax validated; this is not deployment authorization.")
