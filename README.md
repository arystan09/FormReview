# FormReview

FormReview is a Django and PostgreSQL prototype for turning supplier documents into **reviewed, traceable records**. A background worker parses TXT or digital PDF files. A reviewer can inspect each proposed field beside its source quote, fix or mark missing values, then explicitly approve and export the record.

[Watch the captioned walkthrough](docs/walkthrough.md) · [Run the local demo without an API key](#try-it-without-an-api-key) · [Architecture decisions](docs/architecture.md) · [API examples](docs/api-examples.md)

[![FormReview displays extracted fields alongside evidence from a synthetic document](docs/media/02-evidence.png)](docs/walkthrough.md)

- **Review:** Each decision is tied to a source version. Reviewers can accept supported candidates or enter a correction with provenance.
- **Backend:** Django, PostgreSQL and a separate worker; versioned drafts, atomic idempotent approval and immutable records.
- **Verification:** [GitHub Actions passed on the base revision](https://github.com/arystan09/FormReview/actions/runs/46985233338), including PostgreSQL integration, Chromium end-to-end and container smoke tests.

**What the demo proves:** The browser walkthrough exercises the local application with synthetic inputs and prerecorded replay responses. It is not a live model evaluation, a customer accuracy result or a hosted deployment. The [offline experiment](docs/experiment.md) records the regex baseline and the still-unrun live study. Implementation, fixtures, tests and docs were developed with Codex assistance.

## Try it without an API key

Follow [Run locally](#run-locally) to start the web app and worker. Upload the bundled synthetic `datasets/dev/01_complete.txt`, run **synthetic replay**, review the evidence and export an approved record. See [the full replay steps](#keyless-replay-walkthrough) for the suggested corrections and expected flags.

[Development checks](docs/development.md) · [Operations](docs/operations.md) · [Licenses and provenance](docs/licenses.md) · [CV wording](docs/cv.md)

## Evidence review

See [review workflow and conflict handling](docs/review-ux.md). Review canonical
pages beside field candidates, highlight exact evidence and distinguish manual
corrections from accepted suggestions. Save unfinished decisions with **Save partial
draft**; approval still requires five complete decisions and explicit confirmation.
Stale tabs keep local text and offer comparison/manual reconciliation. Selecting a
new extraction run explicitly creates a new active draft and preserves the old one.
Migrate before starting web/worker; existing records/receipts remain attributable.

## Offline evaluation

See [evaluation rules and human-review checklist](docs/evaluation.md). The benchmark
contains 48 supported documents in 16 whole families (30 dev / 18 test). Gold review
is pending; no actual live benchmark or generalization claim. Configs are frozen;
stage 10 additionally measures the unchanged regex on test data; live test outputs remain unavailable.

```sh
uv run python manage.py evaluate --dataset datasets/test/manifest.json --validate-only
uv run python manage.py evaluate --dataset datasets/dev/manifest.json --provider baseline --output work/baseline-001.json
uv run python manage.py evaluate --dataset datasets/dev/manifest.json --provider replay --output work/replay-001.json
```

Evaluation needs no database or key. Reports never overwrite existing paths.
The original 12 documents retain scripted replay coverage; the 18 added dev cases
remain scheduled/unattempted in replay. These counts are not live model accuracy.

## Keyless replay walkthrough

Use the local setup below, sign in as a reviewer and select your workspace. Upload
`datasets/dev/01_complete.txt`, let `process_jobs` parse it, then open its source
page and click **Run synthetic replay**. Keep the worker running, refresh the source
page and choose **Open result** when the job finishes. The preview shows:

- supplier_name: an exact server-highlighted source quote;
- registration_id: deliberately missing in the synthetic output;
- contact_email: deliberately unsupported quote, flagged `quote_missing`, no offset.

Click **Create initial draft from this run** to bind revision 1 to that explicit
run and immutable text version. For each of the five fields, accept an eligible
source candidate, enter a manual correction with reason/provenance, or explicitly
mark an optional field missing with a reason. Name and email cannot be missing.
For this example, accept supplier_name/country/payment_terms_days, mark the optional
registration_id missing, and correct contact_email to `alder@example.test` using
the source Email line with a correction reason and provenance. Save decisions,
inspect the confirmation, explicitly confirm human approval, then export the record.
The record preserves replay provenance and manual corrections; it is not model success. A later extraction does not replace this
draft; selecting a different run explicitly preserves it as a superseded draft. `04_ambiguous_email.txt` demonstrates two source candidates, while
`08_two_pages.pdf` deliberately claims the wrong page. No key is needed. Only the
12 bundled development sources have replay outputs; arbitrary source hashes return
`no_synthetic_replay_fixture` without inventing results.

Replay responses are authored examples with intentional errors, not model results,
a regex baseline or gold labels. The provider receives the stored full prompt,
model, settings, schema, versions and canonical pages; an allowlist excludes labels,
review decisions, user/workspace authority and filenames. A prompt change changes
config/request hashes but does not change an authored replay response. The initial
prompt constant is used only when creating a config; requests use the persisted
config contents and verify its hash/schema/version compatibility.

POST `/documents/{id}/extractions` requires a reviewer session, CSRF and form field
`mode=replay`. It now returns HTTP 202 with `job_id`, `status` and `source_url`,
rather than the earlier synchronous 201 run result. The HTML form redirects to
the source page, which shows job status and its result link. GET `/api/v1/extractions/{id}` exposes owned candidates/flags;
GET `/extractions/{id}` shows the source/field preview. POST
`/documents/{id}/drafts` requires `run_id` and `expected_revision=0` for initial
creation. Existing drafts require their exact revision and same run for an
idempotent response. Selecting another run additionally requires the active draft ID;
stale or implicit replacements receive 409. GET
`/drafts/{id}` shows the owned editor. PATCH `/api/v1/drafts/{id}` requires JSON
`expected_revision` and `decisions`. Optional `partial=true` saves a subset or
unfinished manual decisions without approving; complete saves require all five. A decision contains `action`
(accept/edit/missing), `candidate_id`, `value`, `reason` and `provenance`, with
explicit nulls where unused. Saves increment revision; stale or closed drafts get
409. GET `/drafts/{id}/confirm` binds the revision and decision hash to an approval
form. POST `/drafts/{id}/approve` requires its idempotency key and explicit human
confirmation. Same request returns the same receipt; mismatches get 409. See the review workflow
for explicit run selection with current draft ID/revision. Document
then Draft locks, role rechecking and final validation protect concurrent saves and
approval. GET `/records/{id}` and `/records/{id}/export` remain workspace-owned.

The source page also offers **Create manual-only draft** for sources without a
usable extraction. It records no model run and requires manual provenance/reasons.
Neither extraction nor manual creation replaces an existing draft. Approved records,
receipts and review events are protected by PostgreSQL immutability triggers.
The guard migrations are deliberately irreversible: back up the database before
migrating; do not expect a reverse migration to remove audit protections.

The strict contract requires all five fields, 1/0/2 distinct candidates for
present/missing/ambiguous, and no extras or confidence/offset fields. Quotes are
1–500 characters, values 1–256, claimed pages 1–5. Offsets are half-open Python
Unicode code-point indices into immutable canonical pages, never model output.
Repeated quotes anywhere in the source, missing/wrong-page quotes, absent or
repeated value substrings, missing/ambiguous fields and unresolved terms are
flagged. Exact quote membership does not prove semantic truth. Candidate values
are preserved; only full lexical NetN/Ndays patterns normalize to integers 0–365.
Config, run and candidate records are immutable under PostgreSQL triggers, and
DB constraints validate run hashes and draft source/run references.

Run the requested stage-specific checks against a disposable PostgreSQL server:

```sh
uv run pytest tests/unit/test_evidence.py tests/unit/test_extraction_contract.py tests/integration/test_replay.py
```

These tests replay all 12 real canonical development sources and inspect their
pages. See extraction/fixtures/README.md for the synthetic-output provenance.

## Run locally

Prerequisites: Python 3.12, uv 0.13.9 and PostgreSQL 18 with UTF-8 encoding. Docker
Engine/Compose v2 provides PostgreSQL and the deployment verification environment.
Dependencies are frozen in uv.lock. macOS can run development parsing, but only
Linux enforces the parser address-space limit used by the deployment.

```sh
uv sync --frozen --all-groups
cp .env.example .env
docker compose up -d db
uv run python manage.py migrate
uv run python manage.py bootstrap_workspace --username reviewer --workspace "Local demo"
# Enter a new password at the prompt; it is not echoed or accepted as a CLI flag.
uv run python manage.py runserver 127.0.0.1:8000
```

In another terminal run `uv run python manage.py process_jobs`. Open
http://127.0.0.1:8000/accounts/login, sign in, select the workspace, and upload
`datasets/dev/01_complete.txt` or `datasets/dev/08_two_pages.pdf`. Refresh the source
page to see canonical pages and hashes. Upload `fixtures/parser_negative/scan_like.pdf`
to see an explicit `no_text_page` failure. `process_jobs --once` drains available
jobs and exits. `bootstrap_workspace --role viewer` creates a separate read-only
workspace account; bootstrap never overwrites existing users or grants memberships
in existing workspaces. Membership administration is currently local Django ORM work.

Compose loads .env; local Python uses exported environment variables and development
fallbacks. There is no implicit dotenv loader. Export POSTGRES_HOST/PORT/DB/USER/
PASSWORD overrides if using another local instance. PostgreSQL tests create/drop
`test_<POSTGRES_DB>` on the configured server, with UTF-8/template0; use a dedicated,
disposable server with CREATEDB rights, never a production database.

## Container deployment checks

```sh
docker compose config --quiet
docker build -t formreview:local .
uv run python scripts/check_container.py
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py bootstrap_workspace --username reviewer --workspace "Local demo"
docker compose up -d web worker
```

Web and worker use the same non-root application image (UID 10001), PostgreSQL 18
and a private named volume. The worker has a 512 MiB memory/swap ceiling. Parsing
has a hard 10-second subprocess timeout and Linux 512 MiB address-space/9-second
CPU limits. No OCR, rendering, executable PDF actions, external links or network
processing occurs; the child has no inherited credentials and rejects Python
socket/process operations. This is a constrained text parser, not a general
untrusted-code sandbox. Only deploy the worker on Linux with the resource limits.
The web container has a real HTTP liveness check. Worker health does not reuse
web liveness; supervise worker process failures/restarts separately.

Production requires FORMREVIEW_ENV=production, a unique DJANGO_SECRET_KEY of at
least 50 characters, explicit DJANGO_ALLOWED_HOSTS including 127.0.0.1 for liveness,
non-default POSTGRES_PASSWORD and HTTPS. Configure HTTPS termination deliberately;
proxy headers are not implicitly trusted. Development defaults are local only.
Stop services with `docker compose down`; volumes retain originals and database
state. Do not remove volumes unless intentionally destroying local data.

## Source and access contracts

- GET /health/live is process-only. GET /health/ready checks UTF-8 database access
  and the parse-job table; it does not certify worker progress.
- Session login/logout and workspace selection use CSRF-protected writes.
  Every source lookup filters by the currently selected, server-validated membership.
- POST /api/v1/documents accepts one multipart `file`, reviewer membership and CSRF.
  Returns 202 and a document ID; no parsing runs in the request. The HTML form
  returns 303 to its source page. GET lists at most the latest 100 owned sources.
- GET /documents/{id} shows status/source. GET /documents/{id}/text returns canonical
  JSON after successful parsing. Other workspaces receive 404; no raw-file route exists.
- Maximum 5 MiB file bytes, 5 PDF pages and 20,000 canonical Unicode code points.
  TXT is one page. A PDF with any textless page is rejected, including mixed
  text/image-only documents; image-only text is not OCR. Blank/encrypted/malformed,
  invalid UTF-8, unsupported control characters and unsupported extensions fail.
- Upload admission checks membership, Content-Length and a 5 MiB + 64 KiB request
  envelope before multipart parsing. A streaming upload handler independently caps
  file bytes; fields are limited to 64 KiB/eight entries and one file is allowed.
  Deploy behind a server that enforces request timeouts; Gunicorn uses 30 seconds.
- Originals use exclusive UUID-based private paths, raw SHA-256 and mode 0400.
  Display names are sanitized and never used as paths. Parsing verifies original
  hash. Application file permissions are defense in depth, not protection from a
  privileged host administrator. Crashes before a DB commit can leave unreferenced
  private files; no destructive garbage collector is implemented in this stage.
- Canonical pages strip a leading TXT UTF-8 BOM, normalize CRLF/CR to LF and apply
  NFC. Hash is SHA-256 of UTF-8 compact JSON page arrays (ensure_ascii=False), which
  preserves page boundaries. Parser and normalization versions are stored.
  PostgreSQL triggers reject changes/deletion of documents and text versions.
- Parse jobs claim short DB locks with skip_locked, parse outside transactions,
  and finalize only under their current lease token. A 30-second lease allows
  crash recovery; after three interrupted attempts the job fails explicitly.
  Rejected files are terminal failures. No worker can approve a supplier.

## Verify

```sh
uv sync --frozen --all-groups
make check
uv run pytest --collect-only
docker compose up -d db
make integration
uv run playwright install chromium
uv run pytest -m e2e
uv run python scripts/demo_smoke.py
uv run python manage.py configure_live --help
make container-check
```

`make check` runs Django checks, Ruff, formatting, mypy over all application packages,
and unit tests. `make integration` runs migrations, migration-drift check, real
PostgreSQL tests (including independent workers) and worker help. Test collection
requires exactly one unit/integration/e2e category. CI runs these with PostgreSQL 18
and container smoke checks. Stage-4 browser tests use real Chromium, a real worker
subprocess and PostgreSQL, including a stale browser tab and JSON export. They cover
replay and manual-only approval. SDK tests use mocked HTTP transport; CI never pays
for a model call. `demo_smoke.py` runs those two complete browser workflows.

The original 12 synthetic walkthrough sources and separately authored provisional labels
are described in datasets/dev/README.md. Labels are not independently human-reviewed
gold, parser output or model input. Parser-negative fixtures are separate. There
are no live model results or accuracy claims. Synthetic replay is implemented;
the offline regex baseline is now available through evaluate. The live adapter requires explicit enablement and has no verified live result yet. Approved design/roadmap files were not supplied;
no replacement roadmap or history was invented. See AGENTS.md for permanent contracts.


## Optional owner-enabled live extraction

Do not enable this path without owner credentials and spending authorization.
The only allowlisted model is `gpt-5.4-mini-2026-03-17`. The stored full prompt,
model, settings, JSON schema and normalizer versions are hashed and immutable.
The wire schema is the stored OpenAI-compatible schema; the strict five-field
cardinality and evidence rules are additionally enforced by the server. Schema
validity and quote membership do not establish semantic truth.

The OpenAI SDK sends canonical pages and the stored executable prompt/schema only,
with `store=false`, reasoning effort `none`, output limit 3,000, 30-second transport
and outer wall timeout, retries zero, no tools, fixed official endpoint and no proxy
environment. Labels and human decisions are not provider inputs. The key is read
only from `FORMREVIEW_OPENAI_API_KEY` in the local owner command/worker environment;
Compose does not pass it to web. Do not paste it into a command argument, source,
logs or screenshots. Load it through your private environment/secret mechanism.

After authorization, put the desired executable prompt in ignored private storage,
check current official prices, and configure a finite lifetime allowance locally:

```sh
# Worker environment already contains FORMREVIEW_OPENAI_API_KEY privately.
# Review current prices first; supply those values, not unverified historical prices.
uv run python manage.py configure_live --enable \
  --prompt-file private/live-prompt.txt --limit 1 \
  --input-price "$INPUT_USD_PER_MILLION" --output-price "$OUTPUT_USD_PER_MILLION" \
  --price-checked-on "$(date -u +%F)" \
  --price-source https://developers.openai.com/api/docs/models/gpt-5.4-mini
uv run python manage.py process_jobs
```

Price references expire after seven UTC days. The displayed estimate uses a
conservative input-byte approximation plus maximum output tokens; it is not an
invoice or guaranteed dollar ceiling. See the [official model pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
and [SDK retry documentation](https://github.com/openai/openai-python#retries).
The owner must supply a prompt appropriate to the five-field schema and source
limits; no hidden live prompt is substituted for it.

On the source page, open **Check paid extraction availability and estimate** and explicitly confirm that
single request and estimate. The signed confirmation binds source/config/policy
and an idempotency nonce. A transaction consumes one lifetime attempt before
queuing. Global admission allows one active request, at least 60 seconds between
admissions, and never replenishes/refunds consumed attempts. Changing `--limit`
sets an absolute lifetime ceiling, not additional credits. `--disable` stops new
admission and cancels queued work; it cannot undo a submitted provider request.

The worker durably marks `submitted` before its one network call. Refusals,
truncation, schema errors and rate limits produce explicit terminal outcomes.
Timeouts, connection errors, server errors and worker crashes after submission
remain uncertain and block the global slot. There is no automatic retry. Only an
owner who has stopped the worker and independently established that the provider
request has finished may release an uncertain slot:

```sh
uv run python manage.py configure_live --reconcile-unknown ATTEMPT_UUID \
  --confirm-provider-finished
```

This does not retry or restore allowance. Inspect the owned attempt page for the
provider request ID when returned. Successful output uses the same evidence/review
path as replay, and only the human endpoint can approve. A required live smoke
must record an attributable synthetic attempt/config/run before claiming stage-4
acceptance. `FORMREVIEW_PUBLIC_DEMO=1` blocks domain writes and live admission;
public-demo deployments must contain no key and are not deployed by this project.


## Recovery and boundaries (stage 7)

See [recovery ADR and threat model](docs/recovery-security.md). Parsing and local
replay/baseline jobs have renewable 30-second leases and at most two attempts.
Only the current unexpired token/generation may publish; workers never create or
approve review drafts. Keep `process_jobs` running to reclaim expired work.
No extra queue service is needed. Readiness checks database/schema availability,
not the presence of a running worker.

```sh
uv sync --frozen --all-groups
uv run python manage.py migrate
uv run python manage.py process_jobs
# Separate terminal, after normal login/bootstrap and upload:
uv run python manage.py runserver 127.0.0.1:8000
# Optional local owner/operator baseline job, with actual owned IDs:
uv run python manage.py queue_extraction --membership MEMBERSHIP_ID --document DOCUMENT_UUID --mode baseline
# Always inspect dry-run first; referenced originals are never cleanup candidates:
uv run python manage.py cleanup_artifacts
```

Cleanup's optional `--apply` removes only unreferenced canonical UUID files older
than 24 hours, under a database lock shared with upload publication. It skips
symlinks and never deletes source/config/approval evidence from the database.
Back up private storage and the database together. Stop old workers before schema
upgrade; existing IDs, source versions, runs, drafts and receipts are preserved.
Legacy parser jobs that already used three attempts are retained but cannot retry.

Submitted paid attempts older than 45 seconds become `unknown` (indeterminate)
when the worker next checks them. The consumed attempt and global slot remain;
there is no send/retry path from this state. Owner reconciliation is still required,
followed by a new confirmation for any new paid request. No real paid verification
was performed for stage 7. Linux resource enforcement, Docker and remote CI are
separate verification gates; macOS checks do not prove the Linux memory ceiling.


## Stage 8 measurements

See [measurement semantics and commands](docs/measurements.md). `/metrics` requires
an active staff/operator session and is disabled in public-demo mode. It exposes
bounded installation aggregates without source content or document/workspace labels.
Run previews/API show separate queue/execution duration, reported usage and
usage-times-stored-price cost; unknown/offline values remain null. Estimates are
separate, never presented as bills. No paid benchmark or live accuracy claim.

Two dev-selected executable prompt candidates are frozen in
`datasets/prompt-configs.v1.json`; replay comparison checks payload provenance and
cannot establish real-model prompt quality. Test outputs remain unexecuted.
Run `uv run python scripts/benchmark.py --clients 10` on a local disposable-capable
PostgreSQL server. Output records real hardware/workload/errors and p95, excluding
model/queue/setup. Use the broader branch-coverage command and fixed core helper in
the measurements guide; the tiny formreview package alone is not core coverage.

## Stage 9: local read-only release and source recovery

See [operations](docs/operations.md) for private bootstrap, digest-pinned Compose,
HTTPS checks, encrypted backup, fresh restore, restart and rollback commands.
`FORMREVIEW_PUBLIC_DEMO=1 uv run gunicorn config.wsgi:application --bind 127.0.0.1:8000`
serves `/demo`: only the explicit bundled synthetic manifest, with authored replay
history clearly distinguished from real approval/live extraction. All public-mode
writes, login/admin, private APIs and metrics are denied; workers refuse to run.
No model key belongs on this host.

Recovery requires age and PostgreSQL 18 client tools in PATH. Run
`uv run pytest tests/integration/test_source_recovery.py` against disposable local
PostgreSQL and `uv run pytest tests/e2e/test_hosted_demo_browser.py` with Chromium.
The recovery test invokes the real restore CLI and checks source, row and approval
hashes after decrypting into a fresh database. Public browser tests restart real
Gunicorn; this does not prove external HTTPS or Docker behavior.

External hosting, HTTPS, off-VM delivery and a registry digest remain **unverified**.
The [successful Checks run](https://github.com/arystan09/FormReview/actions/runs/46985233338)
verifies the test workflow on its commit, not a hosted or registry release. No paid calls,
automatic commit/push or resource creation are part of these commands.
