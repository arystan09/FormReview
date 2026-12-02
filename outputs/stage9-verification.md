# Stage 9 local verification — 2026-12-02

Stage 9 of exactly 10; local implementation verified, full stage acceptance pending.
No ScopeCheck/ImportLedger edits, paid requests, provisioning, deployment, commit or
push. No domain migrations added. Owner reported no authorized VM/domain/backup
location. Previous actual live verification and human gold-label review remain pending.

## Commands and observed results

- `uv sync --frozen --all-groups`: passed, 46 packages checked.
- `make check`: settings, Ruff, formatting, mypy and 228 then-current unit tests
  passed. Final standalone lint/format: 152 files; mypy: 89 source files passed.
- `uv run python manage.py check`: passed.
- `uv run python manage.py makemigrations --check --dry-run`: no changes.
- `uv run python manage.py migrate --noinput`: no migrations to apply.
- `uv run pytest --collect-only -q`: 339 tests collected with strict categories.
- Full suite with `--cov=formreview --cov=accounts --cov=documents --cov=extraction
  --cov=reviews --cov=evaluation --cov=operations --cov-branch
  --cov-report=json:work/coverage.json`: **338 passed, 1 skipped** (58.19s).
  Skip is Linux RLIMIT_AS proof on macOS, not a safety pass.
- `uv run python scripts/check_core_coverage.py work/coverage.json`: fixed critical
  core 296/340 branch arcs, **87.06%**, target 80%. This is not whole-project coverage.
- `uv run pytest -m e2e -q`: six real Chromium tests passed, including production-mode
  Gunicorn startup/restart and public mutation denial. Local proxy headers simulate
  trusted Caddy; no real TLS/remote host was used.
- `uv run python scripts/demo_smoke.py`: two real replay/browser workflows passed.
- `uv run pytest tests/integration/test_source_recovery.py -q`: passed with PostgreSQL
  18.7 and age 1.3.2, actual pg_dump/encryption/decryption/pg_restore and CLI invocation.
  It created a fresh disposable database and restored one source, draft, approved
  record and receipt (synthetic test actions). All table fingerprints and references
  matched. `outputs/stage9-local-restore-evidence.json` is actual sanitized evidence;
  the test dropped that disposable database after verification. Off-VM is false.
- `uv run python scripts/build_demo_snapshot.py`: rebuilt source/config/request
  provenance through the actual offline replay interface, no model or approval.
- `uv run pytest tests/unit/test_public_demo.py -q`: 38 passed after final snapshot
  changes; includes mutation/private-read rejection, hostile text escaping, manifest
  hash check, worker/key fail-closed and unsafe restore targets/archive paths.
- `manage.py help`, `configure_live --help`, `process_jobs --help`, and backup,
  restore and HTTPS-smoke CLI help all passed.
- Dev evaluation baseline: `work/stage9-dev-baseline.json`, 30 scheduled/30 complete.
  Replay: `work/stage9-dev-replay.json`, 30 scheduled/12 complete; the other 18 remain
  unattempted. Test manifest `--validate-only` passed; no test outputs or paid tuning.
- `git diff --check`: passed.

An initial full run found a duplicate new pytest filename; it was renamed. A later
full run had one timeout filling an existing contact-email review field, with 336
passes/one skip. The browser rerun and subsequent complete run passed without changing
that existing test or increasing its timeout. This intermittent result is retained
rather than silently discarded.

## Acceptance and remaining gates

| Criterion | Evidence/status |
| --- | --- |
| Read-only public boundary | Real HTTP/Chromium restart + unit tests; anonymous manifest only, every mutation/private route denied |
| Keyless mode | Public settings reject model key; public worker/live dispatch disabled; synthetic replay only |
| Immutable release | Digest-required configuration and artifact/CI attribution workflow prepared; actual registry digest pending |
| Real CI reference | Pending user commit/push/workflow; no remote run claimed |
| Encrypted DB + source recovery | Actual local age/PG restore passed; checks all table hashes and source/approval references |
| Off-VM backup and recovery | Pending authorized independent destination and retrieved-copy test |
| Reachable HTTPS | Pending authorized host/domain/publication and external smoke |
| Non-root container/production Compose | Docker absent (`command not found`); build, health and Compose validation not run locally; CI configured but unexecuted remotely |
| Linux resource proof | Pending Linux execution; macOS skip explicit |

Caddy is also unavailable locally. Config files are not proof of working TLS, Docker,
remote CI or restoration from an independent host. The exported history/record is
an authored demonstration, not a fabricated live run or actual human approval.
The real private approval flow remains separately covered by replay browser tests.
Suggested commit: `deploy review demo and verify source recovery`.
