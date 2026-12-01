import subprocess
import sys

import pytest

from documents import parser
from tests.support import ROOT

pytestmark = pytest.mark.integration


def test_real_parser_process_wall_timeout(tmp_path, monkeypatch):
    original_run = subprocess.run
    observed = []

    def stall(command, **kwargs):
        observed.append(kwargs["timeout"])
        # Inject a shorter deadline, but use a real blocked child and the production
        # timeout/rejection path. subprocess.run kills and waits for its child.
        kwargs["timeout"] = 0.1
        return original_run([sys.executable, "-I", "-c", "import time; time.sleep(20)"], **kwargs)

    monkeypatch.setattr(parser.subprocess, "run", stall)
    with pytest.raises(parser.ParseRejected, match="parser_timeout"):
        parser.parse_original(tmp_path / "unused.txt", "txt", "0" * 64)
    assert observed == [10]


@pytest.mark.skipif(sys.platform != "linux", reason="RLIMIT_AS parser ceiling is Linux-only")
def test_real_parser_memory_ceiling_and_network_denial():
    code = """import importlib.util, resource, socket
spec = importlib.util.spec_from_file_location('parser_process', PATH)
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
def resource_probe(path, kind):
    assert resource.getrlimit(resource.RLIMIT_AS) == (512 * 1024 * 1024,) * 2
    try:
        socket.socket()
    except PermissionError:
        pass
    else:
        raise AssertionError('socket permitted')
    try:
        bytearray(600 * 1024 * 1024)
    except MemoryError:
        return {'error': 'parser_resource_limit'}
    raise AssertionError('allocation permitted')
module.parse = resource_probe
import sys; sys.argv = ['probe', 'unused', 'txt']
module.main()
""".replace("PATH", repr(str(ROOT / "documents/parser_process.py")))
    result = subprocess.run(
        [sys.executable, "-I", "-c", code], env={}, capture_output=True, timeout=10
    )
    assert result.returncode == 0
    assert b'"parser_resource_limit"' in result.stdout
