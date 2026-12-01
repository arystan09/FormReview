# Stage 8 measurements and limitations

Exactly 10 mandatory stages remain; this is stage 8 only. Operational telemetry,
local synthetic latency and offline quality reports are different measurements.
No paid evaluation, hosted monitoring, deployment, independent gold review or live
accuracy claim is part of this stage. Actual live verification remains an open gate.

## Safe diagnostics and private aggregates

The `formreview.operations` logger uses an allowlist-only JSON formatter. It emits
phase, mode, fixed status/error code and a bounded duration when known. It does not
format arbitrary log messages, exceptions, traceback paths or arbitrary extra keys.
No source text, email, quote, full prompt, key, session, user, document or workspace
identifier is a telemetry field or label. SDK/transport logging stays disabled;
Django request/security/server handlers discard request diagnostics. Operator-managed
reverse proxies must likewise avoid logging query strings or credentials.

`GET /metrics` is private installation-wide JSON, requiring an authenticated active
Django staff user. A normal viewer/reviewer is denied, and public-demo mode denies
all access. Staff is an operator account property, not a document/model-supplied role.
The local owner may provision such an account using Django's management commands;
there is still no exposed admin route. The response is `Cache-Control: no-store`.
No Prometheus service or hosted subscription is needed.

Aggregate series are bounded by the fixed phase/mode/status enums in
`operations/logging.py`. They contain count, duration_count, total_ms and twelve
fixed cumulative duration buckets, never individual samples or sensitive payloads.
Duration denominators use duration_count; unknown duration contributes an event but
not a zero-duration sample. Unknown outcomes and fixed failure codes have separate
counts. Current lifetime allowance limit/consumption and indeterminate-attempt count
are read directly from the durable allowance/attempt records. They are not bills.

Updates serialize each aggregate row in PostgreSQL and occur only after a successful
transaction commits. Concurrent increments are tested. Rollbacks cannot leave a
success sample. Telemetry database errors do not fail a completed approval or retry
a provider request. These are best-effort aggregates: process crashes or database
failure can lose an observation. They are not an exactly-once accounting ledger;
use immutable run/attempt/approval records to investigate individual owned work.
No per-document labels are added to solve that limitation.

## Timing and cost semantics

| Measurement | Definition |
| --- | --- |
| queue_wait_ms | First claim/dispatch minus enqueue time; for a reclaimed local attempt, claim minus the expired lease deadline. It excludes execution. |
| parse_duration_ms | Monotonic time for the parser operation and result publication preparation, excluding prior queue wait. |
| provider_duration_ms | Monotonic local execution of the replay/baseline provider or the SDK request including local response decoding; excludes queue and human review. Mode is always explicit. |
| review_elapsed | Approval timestamp minus active-draft creation timestamp, including idle time; emitted once per approved record, not on idempotent retries. Owned record/export exposes this duration separately. |
| review_save / approval | Server service wall duration, including lock/database work; not human reading/dwell time. |
| benchmark HTTP duration | Client-observed local request/response duration, including service/telemetry work; setup, replay, model and queue excluded. |

Timing fields on old immutable runs are null; no fabricated historical zeroes are
backfilled. Interrupted local output cannot publish its measurements under a stale
lease. A dispatched paid crash has unknown provider duration and usage; recovery
records an indeterminate event without inventing a zero-duration request.
Timeout duration is the observed local wait, not proof of remote completion.

Run/API/preview metadata contains reported input/output/cached tokens only when the
SDK response supplies valid bounded counts. Missing/invalid usage is null. Replay,
regex baseline and historical runs have null live-token usage and cost, never fake
live counts. Mock provider tests may carry synthetic usage but are not actual usage
or billing evidence.

`usage_cost_usd` is reported usage multiplied by the immutable admission price
snapshot, rounded to nine decimal places. It is separate from the pre-request
estimate and is not an invoice. When cached input exists but its cached price is
absent from the snapshot, cost is null rather than silently charging a full input
rate. Current owner configuration stores input/output prices; it does not invent a
cached rate. Unknown outcomes remain consumed allowance even when usage/cost is
unknown. Price/model availability must be verified before an explicitly authorized
paid run; this stage neither verifies current prices for spending nor sends paid calls.

## Offline config comparison

See `docs/evaluation.md`. V2 reports add parser implementation/version, normalizer,
evidence and scorer provenance, plus the actual executable config used. Comparison
requires matching dataset/split/parser/scorer/validator/normalizer/evidence versions
and hashes, equal scheduled populations/denominators and the same mode. It validates
config hashes and integer numerator/denominator/rate consistency. Zero denominators
stay null. Missing, ambiguous and malformed-present fields remain separate; failed,
refused and unattempted cases remain in scheduled applicable denominators. A valid
quote for the wrong entity still earns no field-quality credit.

Comparison artifacts show prompt/model/settings diffs and both counts, not a
live-versus-replay leaderboard. Reports include public synthetic executable prompts
as deliberate local comparison artifacts; prompts never enter operational logs or
metrics. Do not publish private/custom config artifacts without review. The CLI
prints only an artifact path and summary counts, never report/prompt contents.

`datasets/prompt-configs.v1.json` freezes two authored candidates selected from dev
failure cases: source-first-v1 and entity-check-v1. Each has a fully hashed replay
config and a matching live-adapter config. They were selected by inspecting dev
semantics, not ranked using a paid experiment. The live variants have not been
executed. Replay consumes the exact frozen prompt/model/settings/schema; identical
scripted scores do not mean the prompts perform equally on a real model. Test
outputs remain unexecuted; test manifest/hash/label validation is allowed. Existing
stage-5 manifests, source fixtures and config freeze remain unchanged.

```sh
uv run python manage.py evaluate --dataset datasets/dev/manifest.json --provider baseline --output work/baseline-v2.json
uv run python manage.py evaluate --dataset datasets/dev/manifest.json --provider replay --config-id source-first-v1 --output work/source-first-v2.json
uv run python manage.py evaluate --dataset datasets/dev/manifest.json --provider replay --config-id entity-check-v1 --output work/entity-check-v2.json
uv run python manage.py compare_evaluations work/source-first-v2.json work/entity-check-v2.json --output work/comparison-v1.json
```

All output commands reject existing paths. A baseline can be compared with another
compatible baseline report, not ranked against replay. No CLI path runs paid evaluation.

## Reproducible benchmark and coverage

Prerequisites: Python 3.12, frozen uv dependencies, local PostgreSQL 18/UTF-8 with
permission to create/drop a dedicated test DB, and Chromium for the full suite.
Configure POSTGRES_* for the local development server, never production.

```sh
uv sync --frozen --all-groups
uv run python manage.py migrate
uv run python scripts/benchmark.py --clients 10 --output outputs/benchmark-stage8-run2.json
uv run pytest --cov=formreview --cov-branch --cov-report=term-missing
uv run pytest --cov=formreview --cov=accounts --cov=documents --cov=extraction --cov=reviews --cov=evaluation --cov=operations --cov-branch --cov-report=term-missing --cov-report=json:work/coverage.json
uv run python scripts/check_core_coverage.py work/coverage.json --output outputs/core-coverage-run2.json
```

The benchmark creates a unique disposable PostgreSQL DB and synthetic artifacts,
seeds ten sources/drafts and reviewed decisions outside timing, then uses ten
concurrent local HTTP clients against a threaded WSGI server. Each client performs
ten owned metadata reads and one unique human-endpoint approval after connection
warm-up. CSRF/session checks and real DB approval locks remain enabled. This automated
synthetic confirmation is not an independent human-review claim. The output includes
hardware/software, workload, request/error counts, median, nearest-rank p95/max and
whether metadata p95<300ms and approval p95<500ms were met. Ten approval samples have
limited precision; p95 is their maximum. It is not production capacity or model latency.
The temporary DB is dropped in finally; output files are never overwritten.

The requested --cov=formreview command covers only that small package, so it cannot
support a core-coverage claim. The broader command covers all application packages.
`check_core_coverage.py` uses actual covered/total branch arcs (not coverage.py's
combined line+branch percentage) for the documented fixed core module list (17 files):
parser/services/leases, extraction schema/evidence/normalization/services/jobs/live
adapter, review services/approval, scorer/comparison, logging/metrics/usage. CLI,
migrations, templates and view wiring are outside this core denominator but remain
in the broader report and mandatory full integration/browser tests. No branches are
marked excluded to inflate coverage. The gate requires at least 80% core branch
coverage; critical access, approval, lease, paid-no-retry and browser tests remain
mandatory regardless of that percentage. Remote CI and Linux/container proof are
separate gates; macOS skips the Linux resource test honestly.


## Observed local benchmark (2026-12-01)

`outputs/benchmark-stage8-final.json` records the final run and its code/dependency
hashes: macOS 26.6 arm64, 10 reported logical CPUs, Python 3.12.16 and PostgreSQL
18.7. Ten concurrent clients issued 100 metadata reads and 10 unique approvals.
Metadata median/p95 were 15.19/23.85 ms; approval median/p95 were 51.39/62.71 ms.
Both phases recorded zero HTTP errors and met their respective 300/500 ms p95
targets on this workload. These values exclude setup/model/queue and cannot predict
production, other hardware, larger datasets or active human review time. An earlier
local run is retained separately; the final artifact is the cited result.

The final comparison artifacts are `outputs/comparison-v1-dev-replay-final.json`
and `outputs/comparison-v1-dev-baseline-repeat.json`. Regex baseline has no prompt,
so its prompt diff is null/not applicable. Baseline reproducibility shows no score
difference. Replay variants each retain 30 scheduled cases, 12 completed and 18
unattempted; identical scripted outcomes are not live-model evidence. Costs and
live token usage in these offline reports are null. Human gold review is pending.


Final verification: 298 passed, one Linux-only skip. The fixed core gate measured
294/338 covered branch arcs (86.98%); see
`outputs/stage8-core-coverage-verified.json`. The exact requested formreview-only
coverage command also passed, but that package has no branch arcs and cannot prove
core coverage. Full details, pending gates and commands are in
`outputs/stage-8-report.txt`.
