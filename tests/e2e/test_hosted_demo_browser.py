import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

import pytest
from playwright.sync_api import expect, sync_playwright

pytestmark = pytest.mark.e2e


def test_public_demo_survives_web_restart_and_worker_refuses():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    environment = {
        **os.environ,
        "FORMREVIEW_PUBLIC_DEMO": "1",
        "FORMREVIEW_ENV": "production",
        "FORMREVIEW_TRUST_PROXY": "1",
        "DJANGO_SECRET_KEY": "synthetic-browser-only-" * 4,
        "DJANGO_ALLOWED_HOSTS": "127.0.0.1",
        "POSTGRES_PASSWORD": "synthetic-unused-browser-password",
    }
    environment.pop("FORMREVIEW_OPENAI_API_KEY", None)
    address = f"http://127.0.0.1:{port}"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(extra_http_headers={"X-Forwarded-Proto": "https"})
        for _ in range(2):
            server = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "gunicorn",
                    "config.wsgi:application",
                    "--bind",
                    f"127.0.0.1:{port}",
                    "--workers",
                    "1",
                ],
                env=environment,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                for _attempt in range(100):
                    try:
                        with urllib.request.urlopen(
                            address + "/health/live", timeout=1
                        ) as response:
                            assert response.status == 200
                        break
                    except (OSError, urllib.error.URLError):
                        assert server.poll() is None
                        time.sleep(0.05)
                else:
                    pytest.fail("Public web did not start")
                page.goto(address + "/demo/alder-replay")
                expect(page.locator("body")).to_contain_text("Alder Parts")
                expect(page.locator("body")).to_contain_text("replay")
                assert page.locator("form").count() == 0
                assert page.request.post(address + "/accounts/login/").status == 403
                assert page.request.get(address + "/metrics").status == 403
            finally:
                server.terminate()
                server.wait(timeout=10)
        browser.close()
    worker = subprocess.run(
        [sys.executable, "manage.py", "process_jobs", "--once"],
        env=environment,
        capture_output=True,
        timeout=10,
    )
    assert worker.returncode != 0
