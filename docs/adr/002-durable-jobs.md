# ADR 2 — PostgreSQL queue and conservative paid dispatch

Status: documents the implemented choice; recorded during stage 10.

Decision: one application image, separate worker process, durable PostgreSQL jobs,
heartbeats/generation fencing and at most two parser/replay/baseline attempts.
Persist paid dispatch before the network call, disable SDK retries, and never retry
an uncertain paid attempt automatically. Finite allowance and one global in-flight
slot prevent shared-budget double-allocation.

Reason: keep recovery/accounting close to transactional product state without a
mandatory broker. Local files and bounded parser subprocesses avoid cloud dependencies.

Tradeoff: conservative uncertainty can retain a paid slot and require operator/human
resolution; this reduces availability rather than risking duplicate charges.

Evidence: independent-process PostgreSQL recovery/admission tests and mocked transport
failures. Actual paid verification remains pending; mocks do not prove provider billing.
