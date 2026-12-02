# ADR 4 — Group-separated synthetic measurement and manifest-only publication

Status: documents the implemented choice; recorded during stage 10.

Decision: freeze full configs on dev; split complete template/identity families;
retain all scheduled cases including failures/unattempted outcomes. Separate replay,
regex and live modes and manual values. Public access reads only a hashed, explicit
synthetic manifest, with no login, writes, private UUID resolution, key or live worker.

Reason: avoid template leakage, missing-field score inflation, fake live claims and
accidental exposure of private originals or records in a portfolio demonstration.

Tradeoff: small public synthetic data cannot establish real-world generalization;
scripted replay cannot rank prompts. Static published history is illustrative and
cannot stand in for human approval or external deployment evidence.

Evidence: grouped-split/scorer/report tests, final-study audit, read-only boundary
and browser restart tests. Human gold review, actual live study, hosted HTTPS and
remote CI/off-VM evidence remain distinct pending gates.
