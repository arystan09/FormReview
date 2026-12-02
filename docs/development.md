# Development and reproducibility

Use Python 3.12, uv, PostgreSQL 18 with UTF-8/template0 and CREATEDB for disposable
tests, and Chromium installed with `uv run playwright install chromium`.
Docker/Compose are needed for actual image/non-root/health/Linux checks. Recovery
requires PostgreSQL 18 pg_dump/pg_restore and age in PATH. No API key is needed for
replay, regex baseline, tests or the incomplete final-study report.

```sh
uv sync --frozen --all-groups
make check
make integration
uv run playwright install chromium
uv run pytest -m e2e
uv run python scripts/demo_smoke.py
make coverage
make container-check
uv run python scripts/prepare_study.py --audit experiments/study-v1.json
```

All tests have exactly one strict unit/integration/e2e marker. Independent PostgreSQL
processes/connections prove locking; Chromium proves UI behavior. CI mocks provider
transport and makes no paid calls. Linux parser resource proof is an explicit skip
on macOS, never inferred from successful macOS parsing.

For the interactive local product, start PostgreSQL (`docker compose up -d db` if
Docker is available), export connection overrides if using another instance, migrate,
then bootstrap a reviewer with a prompted password:

```sh
uv run python manage.py migrate
uv run python manage.py bootstrap_workspace --username reviewer --workspace 'Local synthetic demo'
uv run python manage.py runserver 127.0.0.1:8000
# Separate terminal, same database environment:
uv run python manage.py process_jobs
```

Visit `/accounts/login`, select the workspace and follow [the walkthrough](walkthrough.md).
The bootstrap refuses existing usernames. Compose reads `.env`; Python does not
implicitly load it. Keep private artifacts/keys/sessions out of Git and logs.

To regenerate the actual captioned recording, choose an absent output directory:

```sh
FORMREVIEW_RECORD_DIR="$PWD/work/new-recording" uv run pytest tests/e2e/test_portfolio_walkthrough.py
```

This records about 150 seconds in Chromium with a real worker and disposable DB.
Without the environment variable the same test runs quickly and writes no media.
The captions identify automated synthetic UI actions. No owner review or live model
result is implied. Review screenshots and the entire recording before publication.

A true clean Git checkout containing stage 10 cannot exist until the owner commits.
The delivery records any clean-source export/frozen install check separately. Remote
CI on the eventual commit and actual container/HTTPS checks remain independent gates.
No automatic commit, push or publication is part of development verification.

Codex assistance: implementation, tests, synthetic fixtures, documentation and this
walkthrough were developed with OpenAI Codex assistance. The owner remains responsible
for review, licensing, publication decisions and confirming human-label work. No fake
authorship history, adoption, revenue, performance or independent review is claimed.
