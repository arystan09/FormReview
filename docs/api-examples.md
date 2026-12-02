# Existing API examples (private local installation)

These are request shapes for the implemented routes, not a new token API. Sign in
at `/accounts/login` and POST your own membership selection at `/accounts/workspaces`
first. The session, not a request workspace/model field, supplies authority. Every
write needs a valid session CSRF token. Browser developer tools can inspect actual
requests without exporting cookie/key values into scripts, logs or this repository.
The public `/demo` host rejects these routes and all mutations.

1. `POST /api/v1/documents`, multipart field **file** containing a supported source.
   Response: HTTP 201 with document `id` and `status=queued`. GET the list at the same
   route or source at `/documents/{id}`. The worker parses outside HTTP; owned
   `/documents/{id}/text` returns canonical text/version details after success.
2. `POST /documents/{id}/extractions`, URL-encoded `mode=replay`. Response HTTP 202
   contains `job_id`, `mode`, `status`, `source_url`. After the worker finishes, open
   the source's result link. GET `/api/v1/extractions/{run_id}` for owned candidates,
   server offsets, flags and explicit mode. A job ID is not a run ID.
3. `POST /documents/{id}/drafts`, URL-encoded `run_id={run_id}&expected_revision=0`.
   Initial draft creation binds that exact run/text. Existing drafts require current
   revision; selecting a different run additionally supplies the active draft ID.
   Use the UI's explicit selection form rather than assuming extraction replaced it.
4. GET `/api/v1/drafts/{draft_id}` for current revision/decisions. A partial PATCH
   uses JSON, for example:

   ```json
   {
     "expected_revision": 1,
     "partial": true,
     "decisions": {
       "registration_id": {
         "action": "missing", "candidate_id": null, "value": null,
         "reason": "Optional identifier requires supplier follow-up", "provenance": ""
       }
     }
   }
   ```

   HTTP 200 returns `id`, new `revision`, `decisions_hash`, `confirmation_url` and
   `validation_errors`. It is not approval. A complete save needs all five decisions.
   Stale/closed drafts return 409; retain local text and reconcile explicitly.
5. GET `/drafts/{id}/confirm` and inspect all five decisions. Submit its existing
   CSRF-protected form only after explicit reviewer confirmation. It binds the
   revision, decision hash and idempotency key. A repeat of the same request reuses
   the receipt; mismatch/stale state is 409. Never let a model/worker submit approval.
6. GET `/records/{id}` and `/records/{id}/export` within the same workspace. Actual
   JSON export keys are `id`, `fields`, `snapshot`, `snapshot_hash`, `approved_at`,
   `review_elapsed_ms`. The snapshot retains mode/config/source hashes, decisions,
   actor and manual provenance. IDs and timings vary; no fabricated example receipt
   is included here. Browser regression tests assert actual replay/manual export values.

Name/email are required; optional nulls need reasons. Invalid-evidence candidates
cannot be accepted as supported source. Manual values require reason/provenance.
Registration punctuation/leading zeros are preserved, country is source text, and
only explicit NetN/Ndays terms normalize automatically. No model confidence is exposed.

Paid UI routes exist but remain disabled by default; there is deliberately no paid
curl recipe or live batch command in this document without owner authorization.
