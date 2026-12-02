# Stage 9 operations and required evidence

Exactly 10 stages remain the project plan. Stage 9 local implementation does not
establish hosted acceptance. The owner confirmed no authorized EU VM, domain or
backup destination. Nothing has been provisioned, published or pushed. No registry
digest, remote CI run or external HTTPS result is asserted. Stage 10 is untouched.

## Demonstration boundary

Run `FORMREVIEW_PUBLIC_DEMO=1 uv run gunicorn config.wsgi:application --bind 127.0.0.1:8000`
and visit `/demo`. Only `deploy/demo/manifest.json` entries are published; file
hashes are checked. Snapshot UUIDs never resolve private database objects. The
example contains actual canonical synthetic source and scripted replay candidates;
its correction/history/record are **authored illustrations**, not real human approval
or recorded live extraction. No live example is available. `uv run python scripts/build_demo_snapshot.py` rebuilds
the bundled evidence using the actual config/request builder and replay provider,
validates the five-field schema and computes evidence offsets on canonical pages.
It preserves the explicitly authored history and never inserts domain records. The private product's
approval flow is still tested separately. The public middleware runs before sessions,
rejects every mutation (including login/admin), and blocks all private routes and
metrics. Public workers refuse to start and live processing returns without dispatch.
A model key makes public settings fail startup. Never supply one to this host.

## Proposed resources and cost, not authorization

Planning specification: one EU/Germany VM, 2 shared x86 vCPU, 4 GiB RAM, 40 GiB disk,
Ubuntu LTS, Docker Compose v2, Caddy, PostgreSQL 18, one application release image.
Web has a 768 MiB ceiling; the disabled diagnostic worker has 512 MiB. Reserve
approximately 1 GiB for PostgreSQL and the remainder for OS/Caddy/cache. Start with
10 GiB reserved for encrypted backup staging and monitor disk usage; stop backup
creation before storage exhaustion. There is no hosted extraction worker.

Budget proposal as of 2026-12-02: **€20/month before tax**, not an approved budget
or vendor quote: €6 VM planning allowance, €1 networking, €8 independent backup
storage, €2 domain amortization, €3 contingency. Hetzner's official June 2026
[price adjustment](https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/)
lists CX23 at €5.49/month for Germany/Finland; obtain a current order quote and
confirm availability/specification, IPv4, VAT, bandwidth, backup and domain costs
before choosing a provider. No off-VM product/destination has been selected.

## Private initialization and release

Prerequisites: owner approval for the concrete destination/domain/budget/publication;
Docker/Compose, verified Caddy and PostgreSQL 18 images, DNS access, local age and
PostgreSQL 18 client tools for recovery. Keep SSH restricted to operator addresses;
only 80/443 may be public. Never expose PostgreSQL or Gunicorn host ports.

1. User reviews and commits, then pushes. `checks.yml` runs unit, PostgreSQL,
   Chromium, Linux parser, restore and container tests. User may dispatch
   `release.yml`; it produces a tested image archive, image ID, SHA256, source commit
   and actual CI run URL. It does **not** publish. Record that real run and download
   the artifact. A local image ID is not a registry manifest digest.
2. After publication authorization, load/tag/push that exact image to the owner's
   registry. Record the returned registry digest and source commit; do not rebuild
   between verification and release. Pin app, PostgreSQL 18 and Caddy images using
   `name@sha256:...` in an external environment file based on
   `deploy/production.env.example`. Keep the prior app digest for rollback.
3. Create a private secrets directory (0700) outside Git with distinct strong
   `db_owner_password`, `db_reader_password` and `django_secret_key` files. The Django
   key must exceed 50 characters. Compose mounted secrets must be readable by the
   container UID 10001 without making the parent directory public. Do not put
   passwords in command arguments, logs or the Compose environment file.
4. Export the non-secret environment values, then run:

   ```sh
   uv run python deploy/validate_release.py
   docker compose -f deploy/compose.production.yaml config --quiet
   docker compose -f deploy/compose.production.yaml up -d db
   docker compose -f deploy/compose.production.yaml -f deploy/compose.bootstrap.yaml run --rm web
   docker compose -f deploy/compose.production.yaml up -d web caddy
   ```

   Bootstrap is an explicit private operator process using the same image. It
   migrates built-in/domain schema and grants the public reader SELECT only; it
   does not fabricate approved records or users. Public web receives only the
   reader password and key. Source volume is read-only. Worker profile stays off.
5. Set the approved DNS A/AAAA to the host before starting Caddy. Do not set AAAA
   unless IPv6 routes/firewall work. Caddy obtains HTTPS certificates; its persistent
   data volume retains them. Trust of `X-Forwarded-Proto` is safe only while Gunicorn
   is reachable exclusively through this private proxy network. See
   [Caddy proxy headers](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy).
6. From a separate external machine run:

   ```sh
   uv run python scripts/https_smoke.py --url https://AUTHORIZED_DOMAIN
   ```

   TLS verification stays enabled, redirects are rejected, private routes/mutations
   must fail. Record date, URL, release digest, real CI run and result in an operator
   evidence file. Open `/demo/alder-replay` in a browser too. No current hosted result
   exists; localhost/browser tests are not external HTTPS proof.

## Consistent encrypted backup and fresh restore

Use a trusted private operations environment with PostgreSQL 18 `pg_dump` and
`pg_restore`, and [age](https://github.com/FiloSottile/age). Generate an age identity
on a separate recovery machine (`age-keygen -o /PRIVATE/recovery.identity`), keep it
outside the VM and Git, and give the VM only its public recipient. Backups contain
memberships/source/configs/drafts/approvals and must remain private even for a demo.
Never print decrypted rows, keys or prompts. Decrypted temporary files need private
encrypted local storage; deletion is not guaranteed secure erasure on SSDs.

Export the owner's `POSTGRES_HOST/PORT/DB/USER/PASSWORD` privately, then:

```sh
uv run python scripts/backup.py --artifacts /PRIVATE/source-volume \
  --recipient age1PUBLIC_RECIPIENT --output /PRIVATE/backup-unique.age \
  --receipt /PRIVATE/backup-unique.receipt.json
```

This locks against upload/artifact cleanup and uses one repeatable-read exported
snapshot for the custom DB dump, row fingerprints and referenced immutable files.
See [PostgreSQL pg_dump snapshots](https://www.postgresql.org/docs/18/app-pgdump.html).
Only referenced artifacts are included; logs, keys and orphan work files are not.
Encryption is authenticated age encryption. Existing output paths are refused.

Transfer the ciphertext and receipt to an independently authorized off-VM destination
using authenticated SSH/SFTP; compare SHA256 at that destination, retrieve it to a
fresh recovery environment, then run the check below. A second directory on the
same VM is **not** off-VM. Keep the identity separately from both backup copies.
Off-VM delivery has not occurred: receipts deliberately say `off_vm_verified: false`.
Retention proposal: seven daily and four weekly verified copies, but never delete
the last verified recovery copy; capacity/retention need owner agreement.

```sh
uv run python scripts/restore_check.py --backup /PRIVATE/retrieved.age \
  --identity /PRIVATE/recovery.identity \
  --database test_formreview_restore_UNIQUE_LOWERCASE \
  --artifacts /PRIVATE/new-restore-directory --report /PRIVATE/new-restore-report.json \
  --confirm-disposable-trusted-backup
```

Use a dedicated disposable PostgreSQL server/role allowed to create databases.
The destination name must match `test_formreview_restore_[a-z0-9_]{1,30}` and neither
database nor artifact directory may exist. Only operator-trusted dumps are allowed:
SQL restore executes database definitions. The check compares all public-table row
hashes/counts, raw/canonical/approval hashes and review/record/receipt references.
It retains successful destinations for inspection; on failure it drops only the
new database it created and may retain a partial new artifact directory. It never
restores over the source database. Explicitly remove disposable targets after
inspection. Roles/passwords are not part of pg_dump; reinitialize least-privilege
roles when moving a verified recovery to a new production host.

## Restart, rollback, shutdown

`docker compose -f deploy/compose.production.yaml restart web caddy` restarts the
read-only frontend; `restart db` also requires checking readiness before external
smoke. Restart policies cover VM reboot. The public worker remains disabled;
private worker recovery semantics are documented in `recovery-security.md` and are
covered by independent-process tests. Do not change public mode to recover work.

For rollback, record a verified backup first, set the previous compatible app digest,
then `up -d web caddy` and repeat HTTPS smoke. Stage 9 adds no domain migrations.
For a later incompatible schema, restore into a **fresh separate** destination,
verify, then explicitly switch services; never run destructive restoration in place.

Shutdown: stop Compose without `-v`, verify off-VM recovery, then obtain owner's
confirmation before deleting VM/volumes/IPs/DNS/backups. A stopped VM may still bill;
check provider resources and final invoice. Never automate deletion of source data.

## Local evidence and open gates

`tests/integration/test_source_recovery.py` invokes the real restore CLI against
fresh PostgreSQL databases with age ciphertext and synthetic replay/human-endpoint
approval fixtures. Optional `FORMREVIEW_RECOVERY_EVIDENCE=/PRIVATE/new.json` saves
only counts/hashes. This is a test of recovery, not an actual human review claim.
`tests/e2e/test_public_demo.py` starts and restarts real Gunicorn and checks Chromium
reads and rejected writes. Docker/Linux, external HTTPS, remote CI/registry digest,
and actual off-VM copy/restore remain separate gates when unavailable.
