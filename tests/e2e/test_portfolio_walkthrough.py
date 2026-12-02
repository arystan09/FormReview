"""Optional 150-second recording of real replay UI actions using only synthetic fixtures."""

import json
import os
import time
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from tests.e2e.test_review_flow import fill_replay_decisions, run_browser_replay, upload_source

pytestmark = [pytest.mark.e2e, pytest.mark.django_db(transaction=True)]


def test_portfolio_walkthrough(browser_seed, live_server):
    destination = os.environ.get("FORMREVIEW_RECORD_DIR")
    root = Path(destination) if destination else None
    if root:
        root.mkdir(parents=True, exist_ok=True)
        assert not (root / "walkthrough.webm").exists(), "Choose a fresh recording directory"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        options = {"viewport": {"width": 1280, "height": 900}}
        if root:
            options.update(
                record_video_dir=str(root / "raw"), record_video_size={"width": 1280, "height": 900}
            )
        context = browser.new_context(**options)
        page = context.new_page()
        started = time.monotonic()

        def chapter(text, until, screenshot):
            page.evaluate(
                """text => {
                document.getElementById('recording-caption')?.remove();
                const banner = document.createElement('div'); banner.id = 'recording-caption';
                banner.textContent = 'SYNTHETIC REPLAY · AUTOMATED UI WALKTHROUGH — ' + text;
                banner.style.cssText = 'position:fixed;bottom:0;left:0;right:0;padding:16px;'
                    + 'background:#102e36;color:white;font:18px system-ui;z-index:99999;'
                    + 'pointer-events:none';
                document.body.appendChild(banner);
            }""",
                text,
            )
            if root:
                page.screenshot(path=str(root / screenshot), full_page=True)
                remaining = until - (time.monotonic() - started)
                if remaining > 0:
                    page.wait_for_timeout(remaining * 1000)

        upload_source(page, live_server, browser_seed)
        chapter(
            "Owned upload parsed by a separate worker. Original and canonical hashes retained.",
            28,
            "01-source.png",
        )
        run_browser_replay(page, browser_seed)
        expect(page.get_by_text("Manual review flags: quote_missing", exact=True)).to_be_visible()
        chapter(
            "Authored replay: correct supplier, missing ID, unsupported email "
            "quote. No model call.",
            58,
            "02-evidence.png",
        )
        page.get_by_role("button", name="Create initial draft from this run").click()
        fill_replay_decisions(page)
        chapter(
            "Five explicit decisions. Email correction needs "
            "reason/provenance; optional null needs reason.",
            92,
            "03-decisions.png",
        )
        page.get_by_role("button", name="Save decisions and review confirmation").click()
        expect(page.get_by_role("heading", name="Confirm human approval")).to_be_visible()
        chapter(
            "Approval is a separate confirmation endpoint. This recording "
            "simulates reviewer actions.",
            120,
            "04-confirmation.png",
        )
        page.get_by_label("I have reviewed all five decisions and approve this record.").check()
        page.get_by_role("button", name="Approve reviewed record").click()
        expect(page.get_by_role("heading", name="Human-approved record")).to_be_visible()
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="Export approved JSON").click()
        record = json.loads(Path(downloaded.value.path()).read_text())
        assert record["snapshot"]["mode"] == "replay"
        assert record["snapshot"]["provenance"]["contact_email"]["kind"] == "manual_edit"
        chapter(
            "Saved record preserves replay and manual provenance. Live study "
            "and hosted demo are pending.",
            150,
            "05-record.png",
        )
        video = page.video
        context.close()
        if root:
            video.save_as(str(root / "walkthrough.webm"))
            (root / "capture.json").write_text(
                json.dumps(
                    {
                        "mode": "synthetic-replay",
                        "actor": "automated-browser-test",
                        "actual_human_review": False,
                        "live_provider_calls": 0,
                        "target_duration_seconds": 150,
                        "elapsed_capture_seconds": round(time.monotonic() - started, 3),
                        "notice": (
                            "Real localhost UI and worker; not hosted HTTPS or an owner "
                            "approval claim."
                        ),
                    },
                    indent=2,
                )
            )
        browser.close()
