import tarfile
from io import BytesIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from extraction.live import process_live_once
from operations.recovery import RecoveryError, restore_check, unpack
from tests.unit.test_settings import load_settings

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete", "options"])
@pytest.mark.parametrize("path", ["/demo", "/accounts/login/", "/admin/", "/documents", "/metrics"])
def test_public_mutations_fail_closed(client, settings, method, path):
    settings.PUBLIC_DEMO = True
    assert getattr(client, method)(path).status_code == 403


@pytest.mark.parametrize(
    "path",
    [
        "/metrics",
        "/accounts/login/",
        "/admin/",
        "/api/v1/documents",
        "/records/00000000-0000-0000-0000-000000000000",
    ],
)
def test_public_private_reads_denied(client, settings, path):
    settings.PUBLIC_DEMO = True
    assert client.get(path).status_code == 403


def test_manifest_only_demo_without_database(client, settings):
    settings.PUBLIC_DEMO = True
    assert client.get("/demo").status_code == 200
    response = client.get("/demo/alder-replay")
    assert response.status_code == 200
    assert b"Alder Parts" in response.content
    assert b"replay" in response.content
    assert response["Cache-Control"] == "no-store"
    assert client.get("/demo/unpublished").status_code == 404
    assert client.get("/health/live").status_code == 200
    assert client.get("/").url == "/demo"


def test_public_worker_and_key_fail_closed(settings):
    settings.PUBLIC_DEMO = True
    assert process_live_once() is False
    with pytest.raises(CommandError):
        call_command("process_jobs", once=True)
    result = load_settings(
        {"FORMREVIEW_PUBLIC_DEMO": "1", "FORMREVIEW_OPENAI_API_KEY": "synthetic-do-not-echo"}
    )
    assert result.returncode != 0
    assert "synthetic-do-not-echo" not in result.stderr


@pytest.mark.parametrize("name", ["../outside", "/absolute", "other", "artifacts/../../outside"])
def test_restore_rejects_archive_paths(tmp_path, name):
    archive = tmp_path / "bad.tar"
    with tarfile.open(archive, "w") as stream:
        entry = tarfile.TarInfo(name)
        entry.size = 1
        stream.addfile(entry, BytesIO(b"x"))
    with pytest.raises(RecoveryError):
        unpack(archive, tmp_path / "destination")


def test_restore_refuses_existing_directory_and_non_test_database(tmp_path):
    with pytest.raises(RecoveryError):
        restore_check(tmp_path / "unused", tmp_path / "key", "production", tmp_path / "new")
    with pytest.raises(RecoveryError):
        restore_check(
            tmp_path / "unused", tmp_path / "key", "test_formreview_restore_new", tmp_path
        )


def test_manifest_hash_and_escaping(client, settings, monkeypatch, tmp_path):
    import hashlib
    import json

    from formreview import demo

    settings.PUBLIC_DEMO = True
    monkeypatch.setattr(demo, "ROOT", tmp_path)
    content = json.dumps(
        {"synthetic": True, "mode": "replay", "pages": ["<script>window.attacked=true</script>"]}
    ).encode()
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_bytes(content)
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": "published-synthetic-v1",
                "snapshots": [
                    {
                        "slug": "safe",
                        "file": "snapshot.json",
                        "sha256": hashlib.sha256(content).hexdigest(),
                    }
                ],
            }
        )
    )
    response = client.get("/demo/safe")
    assert b"<script>" not in response.content
    assert b"&lt;script&gt;" in response.content
    snapshot.write_bytes(content + b" ")
    with pytest.raises(ValueError, match="hash_mismatch"):
        demo.published()
