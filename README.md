# FormReview

A Django and PostgreSQL prototype for reviewing data extracted from supplier documents. A reviewer sees each proposed field next to its source quote, can correct it, and approves the record before export.

[Watch the local demo](docs/walkthrough.md) · [Architecture](docs/architecture.md) · [API examples](docs/api-examples.md)

[![FormReview shows extracted fields alongside evidence from a synthetic document](docs/media/02-evidence.png)](docs/walkthrough.md)

## Run locally

Requires Python 3.12, uv, and Docker Compose.

```sh
uv sync --frozen --all-groups
cp .env.example .env
docker compose up -d db
uv run python manage.py migrate
uv run python manage.py bootstrap_workspace --username reviewer --workspace "Local demo"
uv run python manage.py runserver 127.0.0.1:8000
```

In a second terminal, run `uv run python manage.py process_jobs`. Sign in at [localhost:8000](http://127.0.0.1:8000/accounts/login), upload `datasets/dev/01_complete.txt`, and choose **Run synthetic replay**. Review the proposed fields, approve the draft, and export the record. No API key is required for this workflow.

## What was tested

The walkthrough uses synthetic documents and prerecorded extraction responses. It demonstrates the review and export flow, not live model accuracy. The [experiment notes](docs/experiment.md) separate replay, the offline regex baseline, and planned live evaluation.

[Development and tests](docs/development.md) · [Operations](docs/operations.md) · [Licenses and provenance](docs/licenses.md)
