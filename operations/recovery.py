"""Operator-only consistent encrypted backup and never-in-place restore verification."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql


class RecoveryError(ValueError):
    pass


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while block := handle.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def connection(database: str | None = None) -> psycopg.Connection[Any]:
    return psycopg.connect(
        dbname=database or os.environ.get("POSTGRES_DB", "formreview"),
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        port=os.environ.get("POSTGRES_PORT", "5432"),
        user=os.environ.get("POSTGRES_USER", "formreview"),
        password=os.environ.get("POSTGRES_PASSWORD", "local-development-only"),
        autocommit=True,
    )


def command(arguments: list[str], output: Any = subprocess.DEVNULL) -> None:
    env = {
        **os.environ,
        "PGHOST": os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        "PGPORT": os.environ.get("POSTGRES_PORT", "5432"),
        "PGUSER": os.environ.get("POSTGRES_USER", "formreview"),
        "PGPASSWORD": os.environ.get("POSTGRES_PASSWORD", "local-development-only"),
    }
    result = subprocess.run(
        arguments, env=env, stdout=output, stderr=subprocess.DEVNULL, timeout=300
    )
    if result.returncode:
        raise RecoveryError("operation_failed_no_contents_logged")


def table_fingerprints(conn: psycopg.Connection[Any]) -> dict[str, Any]:
    conn.execute("SET TIME ZONE 'UTC'")
    conn.execute("SET DateStyle TO ISO")
    tables = conn.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
    ).fetchall()
    result = {}
    for (name,) in tables:
        digest = hashlib.sha256()
        rows = 0
        for (row,) in conn.execute(
            sql.SQL(
                'SELECT row_to_json(t)::text FROM {} t ORDER BY row_to_json(t)::text COLLATE "C"'
            ).format(sql.Identifier(name))
        ):
            digest.update(row.encode() + b"\n")
            rows += 1
        result[name] = {"rows": rows, "sha256": digest.hexdigest()}
    return result


def backup(destination: Path, private_root: Path, recipient: str) -> dict[str, Any]:
    if destination.exists() or not recipient.startswith("age1"):
        raise RecoveryError("new_output_and_age_recipient_required")
    os.umask(0o077)
    with (
        tempfile.TemporaryDirectory(prefix="formreview-backup-") as temporary,
        connection() as conn,
    ):
        root = Path(temporary)
        # Shared upload lock and exclusive cleanup lock use this same advisory key.
        conn.execute("SELECT pg_advisory_lock(7007001)")
        try:
            conn.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
            row = conn.execute("SELECT pg_export_snapshot()").fetchone()
            assert row is not None
            snapshot = row[0]
            tables = table_fingerprints(conn)
            if not tables or "documents_document" not in tables:
                raise RecoveryError("formreview_database_required")
            command(
                [
                    "pg_dump",
                    "--format=custom",
                    "--no-owner",
                    "--no-acl",
                    "--snapshot",
                    snapshot,
                    "--file",
                    str(root / "database.dump"),
                    "--dbname",
                    os.environ.get("POSTGRES_DB", "formreview"),
                ]
            )
            artifacts = {}
            for workspace, document, expected in conn.execute(
                "SELECT workspace_id,id,raw_sha256 FROM documents_document"
            ):
                relative = f"{workspace}/{document}"
                source = private_root / relative
                if (
                    source.is_symlink()
                    or source.parent.is_symlink()
                    or not source.is_file()
                    or sha(source) != expected
                ):
                    raise RecoveryError("source_artifact_missing_or_changed")
                target = root / "artifacts" / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                if sha(target) != expected:
                    raise RecoveryError("artifact_copy_mismatch")
                artifacts[relative] = expected
            manifest = {
                "schema_version": "source-backup-v1",
                "tables": tables,
                "artifacts": artifacts,
                "dump_sha256": sha(root / "database.dump"),
            }
            (root / "manifest.json").write_text(
                json.dumps(manifest, sort_keys=True), encoding="utf-8"
            )
            conn.execute("COMMIT")
        finally:
            conn.execute("ROLLBACK")
            conn.execute("SELECT pg_advisory_unlock(7007001)")
        archive = root / "bundle.tar"
        with tarfile.open(archive, "w") as handle:
            for item in (root / "database.dump", root / "manifest.json", root / "artifacts"):
                if item.exists():
                    handle.add(item, arcname=item.name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        output = destination.open("xb")
        try:
            with output:
                command(["age", "--encrypt", "--recipient", recipient, str(archive)], output)
        except BaseException:
            destination.unlink(missing_ok=True)
            raise
    return {
        "schema_version": "encrypted-backup-receipt-v1",
        "cipher_sha256": sha(destination),
        "artifacts": len(artifacts),
        "off_vm_verified": False,
    }


def unpack(archive: Path, root: Path) -> None:
    with tarfile.open(archive) as handle:
        members = handle.getmembers()
        names = set()
        for member in members:
            name = member.name
            if (
                name in names
                or not (member.isfile() or member.isdir())
                or Path(name).is_absolute()
                or ".." in Path(name).parts
                or not Path(name).parts
                or Path(name).parts[0] not in {"database.dump", "manifest.json", "artifacts"}
            ):
                raise RecoveryError("unsafe_archive")
            names.add(name)
        handle.extractall(root, members=members, filter="data")


def verify_references(conn: psycopg.Connection[Any], artifacts: Path) -> int:
    checks = [
        (
            "SELECT count(*) FROM reviews_reviewdraft d JOIN documents_textversion t ON "
            "t.id=d.text_version_id WHERE t.document_id<>d.document_id"
        ),
        (
            "SELECT count(*) FROM extraction_extractionrun r JOIN documents_textversion t "
            "ON t.id=r.text_version_id JOIN extraction_extractionconfig c ON "
            "c.id=r.config_id WHERE r.canonical_sha256<>t.canonical_sha256 OR "
            "r.config_hash<>c.config_hash"
        ),
        (
            "SELECT count(*) FROM reviews_approvedrecord r JOIN reviews_reviewdraft d ON "
            "d.id=r.draft_id WHERE r.document_id<>d.document_id OR d.status<>'approved'"
        ),
        (
            "SELECT count(*) FROM reviews_approvalreceipt a JOIN reviews_approvedrecord r "
            "ON r.id=a.record_id JOIN documents_document d ON d.id=r.document_id WHERE "
            "a.workspace_id<>d.workspace_id"
        ),
        "SELECT count(*) FROM pg_constraint WHERE contype='f' AND NOT convalidated",
    ]
    for query in checks:
        row = conn.execute(query).fetchone()
        assert row is not None
        if row[0]:
            raise RecoveryError("restored_reference_mismatch")
    count = 0
    for workspace, document, expected in conn.execute(
        "SELECT workspace_id,id,raw_sha256 FROM documents_document"
    ):
        if sha(artifacts / str(workspace) / str(document)) != expected:
            raise RecoveryError("restored_artifact_mismatch")
        count += 1
    from documents.parser import canonical_hash

    for pages, expected in conn.execute("SELECT pages,canonical_sha256 FROM documents_textversion"):
        if canonical_hash(pages) != expected:
            raise RecoveryError("canonical_hash_mismatch")
    for fields, snapshot, expected in conn.execute(
        "SELECT fields,snapshot,snapshot_hash FROM reviews_approvedrecord"
    ):
        encoded = json.dumps(
            {"fields": fields, "snapshot": snapshot},
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        if hashlib.sha256(encoded).hexdigest() != expected:
            raise RecoveryError("approval_snapshot_hash_mismatch")
    return count


def restore_check(
    backup_file: Path, identity: Path, database: str, artifacts: Path
) -> dict[str, Any]:
    if not re.fullmatch(r"test_formreview_restore_[a-z0-9_]{1,30}", database) or artifacts.exists():
        raise RecoveryError("fresh_disposable_destinations_required")
    os.umask(0o077)
    with connection() as admin:
        if admin.execute("SELECT 1 FROM pg_database WHERE datname=%s", (database,)).fetchone():
            raise RecoveryError("destination_database_already_exists")
        with tempfile.TemporaryDirectory(prefix="formreview-restore-") as temporary:
            root = Path(temporary)
            command(
                [
                    "age",
                    "--decrypt",
                    "--identity",
                    str(identity),
                    "--output",
                    str(root / "bundle.tar"),
                    str(backup_file),
                ]
            )
            unpack(root / "bundle.tar", root / "unpacked")
            contents = root / "unpacked"
            manifest = json.loads((contents / "manifest.json").read_text())
            if (
                manifest["schema_version"] != "source-backup-v1"
                or sha(contents / "database.dump") != manifest["dump_sha256"]
            ):
                raise RecoveryError("invalid_backup_manifest")
            for relative, expected in manifest["artifacts"].items():
                if (
                    not re.fullmatch(r"[a-f0-9-]{36}/[a-f0-9-]{36}", relative)
                    or sha(contents / "artifacts" / relative) != expected
                ):
                    raise RecoveryError("invalid_backup_artifact")
            admin.execute(
                sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(
                    sql.Identifier(database)
                )
            )
            try:
                command(
                    [
                        "pg_restore",
                        "--exit-on-error",
                        "--no-owner",
                        "--no-acl",
                        "--dbname",
                        database,
                        str(contents / "database.dump"),
                    ]
                )
                with connection(database) as restored:
                    if table_fingerprints(restored) != manifest["tables"]:
                        raise RecoveryError("restored_rows_mismatch")
                    count = verify_references(restored, contents / "artifacts")
                artifacts.mkdir(parents=True, exist_ok=False)
                if (contents / "artifacts").exists():
                    shutil.copytree(contents / "artifacts", artifacts, dirs_exist_ok=True)
                with connection(database) as restored:
                    verify_references(restored, artifacts)
            except BaseException:
                # Drop only the database created by this invocation, never an existing target.
                admin.execute(
                    sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(database))
                )
                raise
    return {
        "schema_version": "restore-evidence-v1",
        "status": "verified",
        "cipher_sha256": sha(backup_file),
        "artifacts": count,
        "table_counts": {name: item["rows"] for name, item in manifest["tables"].items()},
        "row_hashes_match": True,
        "references_match": True,
        "destination": database,
        "off_vm_verified": False,
    }
