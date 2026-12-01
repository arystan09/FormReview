# Stage 7 ADR: leases, dispatch uncertainty and authority

Status: implemented locally; exactly 10 mandatory stages remain. Stage 7 adds no
paid experiment, new public provider capability or queue runtime. Stage 4's actual
live verification remains pending owner credentials and explicit spending approval.
No approved design/roadmap was supplied at initialization; this ADR records this
stage's implementation decisions, not invented earlier approvals.

## Durable work and publication

PostgreSQL is the queue. Parsing uses Document→Job's immutable original binding;
local ExtractionJob binds immutable TextVersion, ExtractionConfig, mode and the
hash of the actual provider payload at admission. Baseline gets pages/settings only;
replay gets the full stored executable config/source payload. No truth labels,
review decisions, filenames, user identities or authority enter provider inputs.

A claim uses SELECT FOR UPDATE SKIP LOCKED, increments attempts (the generation),
chooses a fresh UUID lease token and commits before computation. Lease duration is
30 seconds; a separate database connection renews every five seconds only if the
token is still current and unexpired. Renewal stops after 60 seconds of execution;
a hung local attempt consequently loses authority no later than its last lease's
expiry. Normal parser execution also has the stricter 10-second subprocess timeout.
Use synchronized host clocks. Expiry is not cancellation of arbitrary computation.

Publication locks the job and checks running state, token, generation for local
extraction, and unexpired deadline. Result validation, immutable run/candidate creation
and job→run binding commit together. Attempt output is private in-memory until
that fenced transaction; rejected/stale output is discarded, never saved as a
selectable run. A completed job's final generation and run binding are retained.
There are no shared temporary output paths between attempts. Parser TextVersion
creation is similarly fenced and atomic. Neither worker creates, selects, edits or
approves drafts. The synchronous run_replay helper remains for offline fixture setup;
HTTP exclusively enqueues jobs, and the worker is the production publication path.

After a crash, another worker can claim expired work. At most two attempts execute;
an expired second attempt becomes failed/worker_interrupted. Expected parse/provider
rejections are terminal rather than blindly retried. Database errors exit the worker
with a sanitized message; the supervisor/operator restarts it. Finished jobs and
input bindings have database mutation guards. Legacy parser rows with three prior
attempts are retained without rewriting history; no further execution is allowed.
Stop old workers before migrating. Existing immutable evidence and approval IDs are
preserved. Guard migrations are irreversible; downgrade requires a planned restore.

The replay POST now returns 202 job_id/status/source_url; its form redirects to the
owned source. Refresh and open the completed result. Failure codes are allowlisted;
unsupported replay hashes report no_synthetic_replay_fixture. Local operator CLI
queue_extraction supports explicitly labelled regex baseline or synthetic replay,
with active reviewer membership and owned source checks. Evaluation CLI remains
offline and unchanged; frozen benchmark configs and holdout files were not tuned.

## Paid requests: uncertainty is not retry permission

Admission locks the singleton allowance, consumes one durable attempt and reserves
the global slot. Concurrent confirmations cannot exceed the limit; the same signed
nonce returns the same attempt. The worker rechecks key/config/public-demo policy
and active reviewer membership before dispatch. Revocation cancels queued work
without refunding its consumed attempt. Once sent, revocation cannot recall it.

The worker commits submitted/submitted_at before invoking the SDK once. Retries are
zero, transport and outer timeout are 30 seconds, output cap is 3,000 tokens and no
tools are supplied. A crash immediately before sending is deliberately indistinguishable
from one immediately after sending. Submitted work older than 45 seconds becomes
unknown/dispatch_outcome_indeterminate on the next worker sweep. Allowance stays
consumed and the slot stays blocked. Late output cannot publish once recovery has
changed the state. Unknown work has no automatic resend path, including after restart.

Only an owner who stops the old worker and establishes that the provider request
finished may use configure_live --reconcile-unknown with its explicit attestation.
This releases the slot, never refunds or retries. Another paid attempt needs a new
confirmation and remaining allowance. If remote completion cannot be established,
leave the slot blocked and use manual-only review. Local tests mock all paid transport;
a synthetic unknown-outcome demonstration is not evidence of a real provider call.

## Authority and storage audit

| Boundary | Enforcement and covered behavior |
| --- | --- |
| Session to workspace | Active authenticated user plus database membership; body/model workspace or role cannot override it. Upload rechecks user/role under lock. |
| Reads and references | Documents/text, runs/previews, drafts, live attempts, records and export resolve through the session workspace. Cross-workspace IDs are denied. |
| Writes | CSRF middleware, reviewer membership, bounded bodies; draft revisions and explicit selection remain mandatory. Approval still locks Document→Draft and revalidates five decisions atomically. |
| Model/document content | Canonical text is untrusted data; strict five-field output cannot supply role, tools, workspace or approval. HTML uses escaped templates/text nodes. Quote membership is not truth. |
| Downloads/admin | Approved JSON export is owned; no raw artifact or Django admin route is exposed. Source JSON is owned and private responses use no-store. |
| Bounds | Upload stream ≤5 MiB; canonical ≤5 pages/20,000 characters; other write bodies ≤64 KiB; strict decision shapes, bounded strings/candidate IDs, exact source spans. |
| Private files | UUID paths, exclusive creation, restrictive permissions and raw hash checks. Database/source evidence is immutable. No content/keys are logged by worker errors. |

Cleanup defaults to dry-run. It considers only canonical UUID files under canonical
workspace UUID directories, older than 24h, with no Document ID anywhere in the DB.
It skips symlinks/nonregular files. Upload holds a shared PostgreSQL advisory lock
from before storage until metadata commit; cleanup holds its exclusive counterpart
through reference checks/deletion. Failed transactions or terminated uploads may leave
orphans but cannot make committed source files eligible. Neither cleanup mode removes
job history, canonical text, configs or approved evidence. Run against the matching
database/private root with exclusive operator control of that root; a database restore
must be coordinated with its storage backup. Arbitrary local filesystem/database
administrators are trusted and outside these application controls.

## Verification and limits

Recovery tests kill a real subprocess during replay, observe its heartbeat, expire
its lease with bounded injected timing, and reclaim through another real PostgreSQL
worker process. They cover stale generations, exhaustion, immutable job inputs,
baseline separation, no automatic approval and cleanup dry-run/reference safety.
Independent-process live admission proves durable nonce/count behavior; dispatched
crash recovery proves no resend on restart. Provider fixtures fail closed against
unexpected network use. Access tests cover CSRF, tenant IDs, hidden raw/admin paths,
hostile instructions and rejected authority-bearing output. Prior approval/export
and real Chromium tests remain required.

The parser timeout test uses a real blocked child with an injected short deadline.
The Linux-only probe invokes the actual parser entry point, checks its 512 MiB
RLIMIT_AS, denies sockets and attempts an over-limit allocation. It is explicitly
skipped on macOS; Compose memory ceilings need real Linux/container verification.
The Python audit hook is defense in depth, not a universal OS sandbox. No OCR,
universal PDF safety, universal injection resistance, remote exactly-once execution,
live accuracy, independent human label review or complete security assurance is claimed.
Readiness reports database/schema connectivity, not worker liveness; queued/running
status can persist until a worker is started. There is no automatic cloud recovery.

Run make check, make integration, pytest -m e2e and scripts/demo_smoke.py as in README.
Targeted recovery command:

```sh
uv run pytest tests/integration/test_worker_recovery.py tests/integration/test_live_admission.py tests/integration/test_access.py
uv run pytest tests/integration/test_parser_resources.py
uv run python manage.py cleanup_artifacts --help
uv run python manage.py queue_extraction --help
```
