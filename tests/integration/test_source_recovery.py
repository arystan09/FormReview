import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from django.db import connection
from psycopg import sql

from extraction.config import digest
from operations.recovery import RecoveryError, backup, restore_check
from operations.recovery import connection as recovery_connection
from reviews.approval import approve
from reviews.services import save_decisions
from tests.support import decisions_for, draft_case

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


def test_encrypted_fresh_restore_of_source_and_approval(settings, tmp_path, monkeypatch):
    for tool in ("age", "age-keygen", "pg_dump", "pg_restore"):
        assert shutil.which(tool), f"Required recovery prerequisite missing: {tool}"
    _, membership, _, draft = draft_case(settings, tmp_path)
    draft = save_decisions(membership, draft.id, draft.revision, decisions_for(draft))
    approve(membership, draft.id, draft.revision, digest(draft.decisions), uuid.uuid4(), True)
    monkeypatch.setenv("POSTGRES_DB", connection.settings_dict["NAME"])
    identity = tmp_path / "identity"
    subprocess.run(["age-keygen", "-o", str(identity)], capture_output=True, check=True)
    recipient = subprocess.check_output(["age-keygen", "-y", str(identity)], text=True).strip()
    encrypted = tmp_path / "snapshot.age"
    receipt = backup(encrypted, settings.PRIVATE_ROOT, recipient)
    assert receipt["off_vm_verified"] is False
    assert b"Alder Parts" not in encrypted.read_bytes()
    destination = "test_formreview_restore_" + uuid.uuid4().hex[:16]
    report = tmp_path / "report.json"
    try:
        result = subprocess.run(
            [
                sys.executable,
                "scripts/restore_check.py",
                "--backup",
                str(encrypted),
                "--identity",
                str(identity),
                "--database",
                destination,
                "--artifacts",
                str(tmp_path / "restored"),
                "--report",
                str(report),
                "--confirm-disposable-trusted-backup",
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        evidence = json.loads(report.read_text())
        assert evidence["artifacts"] == 1
        assert evidence["table_counts"]["reviews_approvedrecord"] == 1
        assert evidence["table_counts"]["reviews_approvalreceipt"] == 1
        assert evidence["row_hashes_match"] and evidence["references_match"]
        assert not evidence["off_vm_verified"]
        with pytest.raises(RecoveryError, match="already_exists"):
            restore_check(encrypted, identity, destination, tmp_path / "another")
        # Optional local evidence contains only counts/hashes, never source rows or identities.
        if os.environ.get("FORMREVIEW_RECOVERY_EVIDENCE"):
            Path(os.environ["FORMREVIEW_RECOVERY_EVIDENCE"]).write_text(
                json.dumps(evidence, indent=2)
            )
    finally:
        with recovery_connection() as admin:
            admin.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(
                    sql.Identifier(destination)
                )
            )
