# ADR 1 — Immutable canonical text and server evidence anchoring

Status: documents the implemented choice; recorded during stage 10.

Decision: preserve original bytes/hash and NFC/newline-normalized pages/hash/version.
Accept English UTF-8 TXT/digital text PDF only, 5 MiB/5 pages/20,000 canonical characters.
The model proposes bounded exact quotes and literals; the server computes unique
page/value offsets and flags missing, duplicated or wrong-page evidence.

Reason: reviewers need reproducible source references independent of guessed model
offsets. Quote matching is verifiable but cannot establish the intended supplier.

Tradeoff: scans/OCR, complex layout and semantic disambiguation remain outside scope;
malformed email or complex terms retain source text with unresolved flags.

Evidence: parser, extraction-contract, evidence and wrong-entity scoring tests.
