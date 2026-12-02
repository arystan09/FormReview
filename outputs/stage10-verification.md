# Stage 10 handoff — 2026-12-02

Exactly 10 mandatory stages. This final stage's unaffected local work is implemented;
**full final acceptance is incomplete**. No actual live study, owner label-review
confirmation, hosted HTTPS, attributable remote CI/registry digest or off-VM restore
is claimed. No ScopeCheck/ImportLedger edits, paid calls, resources, deployment,
commit or push occurred. No product schema or endpoint changed.

## Delivered behavior and files

- `evaluation/study.py`, `scripts/prepare_study.py`: offline held-out baseline and
  explicit 72-slot paired live schedule. Audit recomputes raw outputs/scores and
  checks frozen config/dataset/parser/scorer/build attribution. No live dispatch.
- `experiments/study-v1.json`: actual 18-case baseline outputs/metrics; 72/72 live
  unattempted, 36 per config, zero attempts/completions, null live metrics/cost/usage.
  `configs.json` preserves the full unchanged stage-8 configs. Gold and frozen regex,
  scorer/parser/prompt files were not edited after holdout results.
- `experiments/label-review.json`: owner review pending; no invented reviewer/date.
  `artifacts.json`: actual delivered hashes, mode and 150.00-second media attribution.
- `docs/media/walkthrough.webm`: real local Chromium replay/worker/confirmation/export,
  measured with FFmpeg at 00:02:30.00, VP9 1280×900/25fps. Captioned, no audio, explicitly
  automated UI actions; not owner approval or live AI. Five actual screenshots inspected,
  plus a decoded video frame to verify visible manual/source separation. Media remains local.
- README, experiment/walkthrough/architecture/development/API/licenses/CV docs, four
  ADRs and dataset provenance. CI now includes study audit after user push.

## Results and exact checks

Environment: macOS ARM64, Python 3.12.16, PostgreSQL 18.7, Chromium via locked
Playwright, age 1.3.2 and PostgreSQL 18 client tools. Private local PG socket/port
55432; regression used dedicated `test_formreview_stage10_regression`, recording/
smoke used disposable `test_formreview_utf8`. No production database was used.

- `uv sync --frozen --all-groups`: passed, 46 locked packages.
- Fresh non-ignored source export into `work/clean-stage10`, fresh `.venv`,
  `uv sync --offline --frozen --all-groups`: passed after explicitly selecting the
  available Python 3.12 interpreter with `UV_PYTHON`; the first attempt could not
  discover that interpreter. Django check and **236 unit tests** passed in that
  export (before the two final artifact-integrity tests were added).
  This is not a clean committed stage-10 checkout; that gate needs the user's commit/CI.
- `uv run ruff check .`: passed; `uv run ruff format --check .`: 169 files formatted.
- `uv run mypy formreview accounts documents extraction reviews evaluation operations`:
  passed, 90 source files.
- Django `check`, `makemigrations --check --dry-run`, `migrate --noinput`: passed;
  no changes detected/no migrations to apply. Existing management help and final-study
  CLI help passed.
- `uv run pytest --cov=formreview --cov=accounts --cov=documents --cov=extraction
  --cov=reviews --cov=evaluation --cov=operations --cov-branch
  --cov-report=json:work/stage10-coverage.json -q`: **348 passed, 1 skipped**, 82.78s.
  Real PostgreSQL/browser/worker/recovery tests included; provider transports mocked.
  The skip is Linux-only parser address-space enforcement on macOS, not a pass.
- `uv run python scripts/check_core_coverage.py work/stage10-coverage.json`:
  **296/340 critical-core branch arcs, 87.06%**, target 80%. Existing fixed core list;
  not a whole-project coverage claim and not a substitute for critical tests.
- `uv run python scripts/demo_smoke.py`: two real replay/browser workflows passed.
- `FORMREVIEW_RECORD_DIR="$PWD/work/stage10-capture" uv run pytest
  tests/e2e/test_portfolio_walkthrough.py -q`: passed. A second capture also passed;
  delivered media uses the first capture, trimmed at unchanged speed to 150 seconds.
- `uv run python scripts/prepare_study.py --output experiments/study-v1.json` and
  `--audit experiments/study-v1.json`: passed. New runs must use a fresh output path.
- `uv run python manage.py evaluate --dataset datasets/test/manifest.json --validate-only`:
  both manifests, hashes, gold spans and grouped split passed. This is automatic
  structural validation, not independent human review.
- Artifact tests check actual file hashes and credential/session/private-key patterns;
  screenshot/video inspection found only synthetic `.test` data, no actual credentials.
  This is a bounded local secret review, not a universal proof against disclosure.
- `git diff --check`: passed. No changes to gold, prompts, parser, regex or scorer.
- Docker production Compose validation and image build: **unavailable**, `docker:
  command not found`. Caddy unavailable too. No container/Linux/remote-CI/HTTPS pass inferred.

During development one new negative test changed an already-missing field to missing
and therefore made no change; its stimulus was corrected to an invalid fabricated
status. No scorer or labels were altered to make results better. Final suite passes.

## Acceptance evaluation

| Requirement | Actual evidence/status |
| --- | --- |
| Real live results or explicit incomplete study | Explicit incomplete: 72 scheduled, zero attempted; no live ranking/accuracy/cost |
| Frozen versions and raw coverage | Full configs + source/code/dataset hashes and all paired slots; raw regex outputs audited |
| Measured neutral/negative findings | Regex 0/75 present-field and 0/18 all-five against provisional labels; retained without tuning |
| Independent owner label review | Pending; automatic checks passed; no person/date invented |
| Working local keyless workflow | Real worker/PG/Chromium, export assertions, 150-second recording and screenshots |
| Hosted demo / remote CI / immutable registry digest | Pending authorized host/domain and user publication; no URL/run/digest fabricated |
| Backup/restore | Real local encrypted restore regression passed; independent off-VM copy/restore still pending |
| Container/Linux resource proof | Pending Docker/Linux environment; explicit macOS skip |
| Clean checkout | Fresh-source/frozen-install unit check passed; committed checkout/remote CI pending user action |
| Honest README/CV/provenance and secrets | Explicit replay/manual/live separation; Codex assistance disclosed; artifact checks passed |
| License/provenance | Dependency inventory and synthetic origin documented; owner project/data/media license choice pending |

## Reproduction and stop point

Python 3.12 and uv suffice for the offline study:

```sh
uv sync --frozen --all-groups
uv run python scripts/prepare_study.py --output work/new-study.json
uv run python scripts/prepare_study.py --audit experiments/study-v1.json
```

Interactive review additionally needs PostgreSQL 18, migration, prompted reviewer
bootstrap, web and a separate `process_jobs` worker; exact commands are in
`docs/development.md` and README. Browser checks need Chromium; recovery needs age
and PG18 clients. Docker deployment commands cannot run in this environment.
There is no authorized live batch command; the offline script never sends requests.
Read `docs/experiment.md` for fair future allocation, unknown outcomes and budget gates.

Suggested commit: `publish live extraction study and product walkthrough`.
The wording is the user's intended commit; it does not mean a live study or external
publication occurred. User reviews and commits. No further stage is implemented.
