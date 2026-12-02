# FormReview implementation boundaries

This is the new FormReview project. Never edit ScopeCheck or ImportLedger.
There are exactly **10 mandatory stages**. Work on one authorized stage only.
Stage 1 establishes the foundation. A keyless replay walkthrough is due after
stage 3; the full MVP is due after stage 4. Stage 2 adds owned uploads and immutable canonical parsing. Stage 3 adds synthetic replay, immutable extraction config/evidence and an initial
review preview. Stage 4 adds guarded live admission and human review/approval.
Stage 5 adds the grouped public synthetic dataset and offline baseline/replay scoring.
Stage 6 adds side-by-side evidence review, partial saves and explicit draft selection.
Stage 7 adds bounded lease recovery, dispatch uncertainty and authority-boundary checks.
Stage 8 adds private bounded telemetry, comparable config reports and local measurement.
Stage 9 adds local read-only deployment/recovery tooling; external gates are pending.
Stage 10 adds the offline final study and recorded walkthrough; live/owner-review gates
remain pending. Earlier stage-specific stop instructions below are historical scope
boundaries; stage 10 is the current authorized final scope. Actual paid verification is a required
gate until owner credentials and explicit spending authorization are supplied.
No approved design/roadmap files were supplied at initialization. Do not invent
implementation history or fill in a replacement roadmap. Obtain the approved
stage scope before implementing a later stage.

Read this file, supplied design/roadmap, Git status, code and verification commands
first. Preserve unrelated changes; verify previous-stage assumptions and report
material conflicts. Do not automatically initialize Git, commit, push, deploy,
make paid calls or provision billable resources.

## Permanent compatibility contracts

- Python 3.12, Django 5.2/DRF, PostgreSQL 18/psycopg; templates/local JS.
  Eventually one application image serves web and a durable job worker. No
  mandatory Redis, Celery, S3, vector database, LangChain or agents.
- English UTF-8 TXT/digital text PDF only; private local files; at most 5 MiB,
  5 pages and 20,000 canonical characters. No OCR/scans/DOCX/URLs/CRM/payments.
- Exactly supplier_name, registration_id, contact_email, country,
  payment_terms_days. Name/email required for approval; other nulls require
  reviewer reasons. Preserve registration punctuation/leading zeros; no government
  verification. Country is source text. Normalize only explicit lexical NetN/Ndays
  to 0–365; otherwise unresolved.
- present/missing/ambiguous have 1/0/2 distinct candidates. value_text must occur in
  exact bounded page quotes. Server locates unique quotes in immutable NFC/newline
  normalized canonical pages, derives offsets and flags duplicate/missing/wrong-page
  evidence. Membership is not semantic truth. No model confidence percentages.
- Immutable hashed config includes executable prompt_text/model/settings/schema/
  normalizer versions; actual live payload uses it. Labels/reviewer/gold decisions
  never enter provider requests. Distinguish replay, regex baseline and live.
  Model receives canonical text and returns one structured response; no tools.
- Session membership supplies workspace/role; CSRF on writes. Documents/models
  cannot grant authority/approval. Drafts use expected_revision; extraction never
  silently overwrites review.
- Human approval validates five decisions and active draft under Document→Draft
  locks in one transaction, unique approved document and idempotent receipt.
  Manual overrides require provenance/reason. No automatic or worker approval.
- Paid mode defaults disabled: owner-configured finite durable allowance,
  allowlisted config/key and explicit per-request confirmation; at most one live
  request/run, 3,000 output tokens, 30 seconds; no hidden SDK/uncertain retries.
  Public demo read-only/keyless. Paid calls/publication/resources need authorization.
- Never log keys, sessions, emails, raw text, quotes or full prompts. Use synthetic
  data and mock provider calls in CI. Real PostgreSQL independent connections or
  processes prove concurrency; real browsers prove JS behavior. No invented passes.

Do not scaffold later capabilities. Stage 4 permits finite LiveAllowance and durable
LiveAttempt, draft decisions, ReviewEvent, ApprovedRecord and ApprovalReceipt.
LiveAttempt records the pre-network submitted state separately from immutable runs.
No automatic approval, uncertain-request retries, or paid CI calls.
Use focused typed modules. Verification: `make install`, `make check`,
`uv run pytest --collect-only`, `uv run python manage.py help`,
`make container-check`. Missing Docker or remote CI is a pending gate, never a pass.
Stop after reporting acceptance evidence and suggesting the intended commit:
`publish live extraction study and product walkthrough`.

Stage 2 checks additionally require PostgreSQL 18 with UTF-8 encoding:
`make integration`. Tests create/drop a dedicated test database; never point them
at a production server. PDF parsing has a 10-second subprocess wall timeout, Linux
512 MiB address-space limit and a 512 MiB Compose worker ceiling. macOS development
does not prove the Linux memory ceiling. No OCR. Live calls require explicit owner authorization. Keep provisional labels
separate from parser output; never call them independently human-reviewed truth.

Stage 3 checks: `uv run pytest tests/unit/test_evidence.py
tests/unit/test_extraction_contract.py tests/integration/test_replay.py` (one command).
Replay is visibly synthetic, restricted to bundled source hashes, and must consume
the actual stored config payload. Never derive model offsets or claim quote
membership is truth. Initial draft creation binds an explicit run/text version;
new extraction must not replace it. Stage 4 editing uses expected_revision; approval locks Document then Draft,
revalidates five decisions, and atomically creates an immutable record/receipt/event.

Stage 4 verification additionally requires `uv run playwright install chromium`,
`uv run pytest -m e2e`, `uv run python scripts/demo_smoke.py` and
`uv run python manage.py configure_live --help`. Browser tests use real Chromium,
a real worker subprocess and disposable PostgreSQL. Provider tests mock transport.
Actual live smoke, Docker/Linux resource proof and remote CI cannot be inferred
from offline passes. Never declare full milestone acceptance without live evidence.


Stage 5 scope: 48 supported documents, 16 complete families × 3 variants, 10/30 dev
and 6/18 test. No product migration or new product endpoint. Explicit separately
specified gold expectations are not baseline/parser/model outputs; human review
remains pending. The dataset is public synthetic, not author-blind. Preserve legacy
walkthrough bytes. Unsupported parser fixtures stay outside manifests.

Offline baseline receives canonical pages and frozen settings only. Replay remains
visibly scripted; its 18 uncovered dev cases must remain scheduled/unattempted.
Reports separate normalizable present accuracy, malformed-present handling, missing,
ambiguity, evidence validity and all-five correctness. Never count manual correction
as model success or drop failed/refused/unattempted scheduled cases. Test split is
validation-only in stage 5; freeze configs before any future authorized test outputs.
No paid benchmark. Read docs/evaluation.md for exact rules and review checklist.

Stage 5 checks: `uv run python manage.py evaluate --help`, dev evaluate for baseline
and replay, test `--validate-only`, deterministic dataset rebuild, all existing checks.
Default report paths are outputs/evaluation-v1-dev-baseline.json and
outputs/evaluation-v1-dev-replay.json; use a fresh --output path for reruns.


Stage 6 permits partial unresolved draft decisions but no approval bypass. All five
complete decisions remain mandatory at confirmation/approval. Manual spans require
unique server anchoring and a value match; manual overrides require provenance and
reason. Invalid-evidence candidates cannot be accepted as supported source.
Re-extraction never mutates review. Explicit run selection locks Document→Draft,
checks current draft ID/revision, preserves the superseded draft and creates an
empty active draft. At most one active draft and one approved record per document.
Existing draft/record IDs and provenance remain attributable. Browser conflicts
retain local text; comparison/reconciliation is explicit, without auto-merge or
last-write-wins. No localStorage of private review data.
Read docs/review-ux.md. Verify full checks, `uv run pytest -m e2e` and
`uv run pytest tests/integration/test_review_conflicts.py`. No later-stage work.


Stage 7: read docs/recovery-security.md. Parser and replay/baseline jobs use 30s
leases, 5s heartbeats (bounded to 60s), token/generation fencing and at most two
attempts. No stale publication, draft creation or approval by workers. Replay HTTP
queues work and returns 202; source status/result links replace synchronous preview.
Paid submitted attempts expire to unknown after 45s, retain the slot/consumption,
and never resend automatically. Cleanup defaults to dry-run and locks against uploads;
never remove referenced source/config/approval evidence. Verify worker recovery,
live admission and access integration tests, full prior checks and real browser
workflow. Resource probes use real subprocesses; macOS skips Linux RLIMIT_AS proof.
No paid calls or later-stage work authorized by these checks.


Stage 8: read docs/measurements.md. Never label metrics by IDs or log source text,
emails, quotes, full prompts, keys or sessions. Metrics require a staff session and
are disabled in public demo. Unknown durations/usage/cost are null, not invented zeroes.
Keep price-snapshot arithmetic separate from estimates and bills. Comparison is
same-mode/same-dataset/parser/scorer/normalizer only; all scheduled applicable cases
remain in denominators. Frozen prompt candidates use dev only; no held-out outputs
or paid experiment. Benchmark only a dedicated disposable local database and publish
hardware/workload/errors. Require >=80% actual core branch arcs with the fixed helper,
plus all mandatory critical and browser tests independently. No coverage exclusions
to inflate the result. No stage 9 work, paid calls, deployment, commit or push.

Stage 9: read docs/operations.md. Only the explicit hashed synthetic snapshot
manifest is anonymous; it is authored replay illustration, never a fabricated
human-approved or live record. Public mode rejects every mutation/login/admin and
private read, has no model key, and disables workers/live dispatch. Private APIs
retain membership checks. Use one immutable release image and private DB/artifact
volumes. Recovery uses age-encrypted consistent DB snapshots plus referenced files;
restore only to fresh explicitly disposable test_formreview_restore_* databases
and absent artifact directories. Never overwrite live data or expose decrypted
contents. Owner has no authorized VM/domain/off-VM destination: do not provision,
publish or transfer externally. Local tests do not establish HTTPS/off-VM/remote CI
acceptance. Record actual remote CI and registry digest only after user publication.
Stage 9 supersedes the earlier stage stop instructions; exactly 10 stages remain.
No stage 10 work. Intended commit: deploy review demo and verify source recovery.

Stage 10 is now the sole authorized final stage (exactly 10 total). Read
`docs/experiment.md`, `docs/walkthrough.md`, `docs/development.md` and the existing
operations gates. Preserve the stage-8 full config freezes and original gold. The
final offline study runs the frozen regex on 18 held-out cases; it must retain the
negative results and all 72 planned live slots as unattempted until real authorized
execution exists. No current live evaluate CLI or owner label-review confirmation
is claimed. Changing labels/prompts after test output invalidates the comparison.
Automated browser approval in a synthetic recording is not human owner review.
Record actual media duration, artifact/source/config hashes and test results. No
live spending/hosting/publication/license grant is authorized here. Existing external
and independent review gates remain pending. No eleventh stage. Stop after the
completion report; intended commit: publish live extraction study and product walkthrough.
