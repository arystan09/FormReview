# ADR 3 — Explicit decisions, revision checks and atomic approval

Status: documents the implemented choice; recorded during stage 10.

Decision: source membership is not approval. Require five explicit decisions,
name/email, reasons for optional nulls and manual provenance/reasons. Partial drafts
are permitted; approval locks Document then Draft and validates the active revision,
role, final schema and idempotency key before one immutable record/receipt/event.

Reason: model/document text cannot authorize writes, and stale browser tabs must
not silently overwrite another review. The browser keeps unsaved text for manual
reconciliation rather than last-write-wins or private localStorage persistence.

Tradeoff: more explicit reviewer actions and conflict resolution. Manual correction
is stored separately and never counted as model extraction success.

Evidence: real PostgreSQL conflict/rollback/concurrency tests and Chromium two-tab,
keyboard, hostile-text and full replay approval tests. Test automation driving the
human endpoint is not a claim that the owner reviewed dataset labels.
