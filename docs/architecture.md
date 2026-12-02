# FormReview architecture

A Django 5.2 application serves templates/local JavaScript and owned JSON routes.
The same image runs a separate durable worker; PostgreSQL 18 is the queue, state and
transaction authority. Private local files hold immutable originals. No Redis,
Celery, S3, vector store, OCR or agent loop is required.

```mermaid
flowchart LR
    Reviewer -->|session + CSRF| Web[Django web]
    Web -->|workspace ownership| DB[(PostgreSQL)]
    Web --> Files[Private original files]
    Worker[Same-image worker] --> DB
    Worker --> Parser[Bounded parser subprocess]
    Files --> Parser
    Parser --> Text[Immutable canonical pages]
    Text --> Extract[Replay / regex / guarded live]
    Config[Immutable executable config] --> Extract
    Extract --> Evidence[Server-anchored candidates + flags]
    Evidence --> Draft[Revisioned human draft]
    Draft -->|explicit human endpoint| Record[Immutable record + receipt]
```

The model sees only canonical pages and stored executable config; it has no tools,
workspace role or approval authority. Labels and reviewer decisions never enter
provider payloads. Paid attempts durably record pre-network dispatch and consume
finite allowance even when remote outcome is uncertain. Workers publish only their
current lease generation. Approval locks Document then Draft, validates all five
explicit decisions and active revision, and atomically creates the unique record,
receipt and event. Re-extraction never replaces a draft without explicit selection.

Four ADRs document existing implementation decisions, not invented historical votes:

1. [Canonical source and evidence](adr/001-canonical-evidence.md)
2. [PostgreSQL workers and live uncertainty](adr/002-durable-jobs.md)
3. [Human approval and revision conflicts](adr/003-human-approval.md)
4. [Synthetic evaluation and public boundary](adr/004-evaluation-public-demo.md)

Operational caveats and remaining external gates are in [operations](operations.md).
The parser's bounded subprocess is not a universal PDF sandbox, and quote membership
is not semantic truth. Registration IDs are not government-verified and countries
are literal source text, not inferred jurisdictions.
