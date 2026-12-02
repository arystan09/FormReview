# A 150-second FormReview walkthrough

[Watch the local captioned WebM recording](media/walkthrough.webm) (1280×900,
150.00 seconds, no audio). It records real Chromium interactions with Django,
PostgreSQL and worker subprocesses using a synthetic document. The browser test
simulates a reviewer through the normal confirmation endpoint; this is **not**
an assertion of actual owner review, model inference or hosted deployment.
Captions are added by the recording harness, not a new product feature.

| Time | What to notice |
| --- | --- |
| 0–28s | Sign in, select owned workspace, upload, worker parsing; original/canonical hashes |
| 28–58s | Explicit synthetic replay and intentional unsupported email quote |
| 58–92s | Five decisions; optional missing-ID reason and manual email correction/provenance |
| 92–120s | Separate confirmation with revision/config/source and all five decisions |
| 120–150s | Saved record/export; replay and manual provenance retained; final gates pending |

Screenshots: [canonical source](media/01-source.png),
[evidence/flags](media/02-evidence.png), [field decisions](media/03-decisions.png),
[confirmation](media/04-confirmation.png), [record/provenance](media/05-record.png).
All visible names/emails are bundled synthetic `.test` data. IDs identify disposable
test rows, not customers. No credentials/session cookies/API keys are included.
`media/capture.json` identifies the automated actor and original capture timing;
the delivered video is trimmed to exactly 150 seconds without changing its speed.

## Reproduce the keyless workflow

Follow the README local setup: frozen Python dependencies, PostgreSQL 18, migrations,
reviewer bootstrap, web process and separate `process_jobs` worker. No model key.
Upload `datasets/dev/01_complete.txt`, refresh after parsing, choose **Run synthetic
replay**, refresh, **Open result**, then **Create initial draft from this run**.
Accept supplier_name/country/payment_terms_days from their candidates. Mark optional
registration_id missing with a reason. Correct contact_email to the source's
`alder@example.test`, with a reason and `Page 1 Email line` provenance. Save decisions,
inspect the confirmation, explicitly confirm and approve; export the record.

The missing-ID choice intentionally demonstrates an optional unresolved decision;
the source does contain an identifier. A real reviewer could instead transcribe it
with supported manual provenance. Do not equate this scripted choice with gold truth.
Name/email cannot be missing. Invalid evidence cannot be accepted as verified source.

For ambiguous candidates, use `datasets/dev/04_ambiguous_email.txt`; for parser
rejection use `fixtures/parser_negative/scan_like.pdf`. No OCR is performed. Two-tab
conflicts and manual-only fallback are covered by separate real-browser tests.

The final study's measured regex failures and 72 unattempted live slots are described
in [experiment](experiment.md). The public static demo is a separate, read-only
presentation; no external HTTPS deployment exists yet. The four ADRs and API
examples explain how to audit provenance rather than trusting a screenshot alone.
