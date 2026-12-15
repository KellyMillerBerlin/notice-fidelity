"""Automated accessibility scan with axe-core in a real browser.

The app runs in its own uvicorn process, the same way it runs in production,
and Playwright drives headless Chromium against it. Any axe violation fails
the test, and the failure message names each rule and offending element.
"""

import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Page, sync_playwright

AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
AXE_OPTIONS = {
    "runOnly": {"type": "tag", "values": AXE_TAGS},
    "resultTypes": ["violations"],
}
STARTUP_TIMEOUT_SECONDS = 10.0

# A page with known problems, used to prove the scan really reports them:
# no lang attribute, an input without a label, and two tiny adjacent buttons.
BROKEN_HTML = """<!DOCTYPE html>
<html>
<head><title>Broken page</title></head>
<body>
<main>
<h1>Broken page</h1>
<input type="text">
<button style="width:10px;height:10px;padding:0;margin:0">A</button><button
 style="width:10px;height:10px;padding:0;margin:0">B</button>
</main>
</body>
</html>
"""


def _free_port() -> int:
    # Port 0 asks the OS for any unused port; we read it back and release it.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
        return port


def _wait_until_ready(url: str, process: subprocess.Popen[bytes]) -> None:
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"uvicorn exited early with code {process.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, ConnectionError):
            pass
        time.sleep(0.1)
    raise RuntimeError(f"Server not ready at {url} after {STARTUP_TIMEOUT_SECONDS}s")


@pytest.fixture(scope="module")
def live_server() -> Iterator[str]:
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "notice_fidelity.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ]
    )
    # try/finally so the server stops even if startup or a test fails.
    try:
        _wait_until_ready(f"{base_url}/healthz", process)
        yield base_url
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


@pytest.fixture(scope="module")
def page() -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            yield browser.new_page()
        finally:
            browser.close()


def run_axe(page: Page) -> list[dict[str, Any]]:
    results = Axe().run(page, options=AXE_OPTIONS)
    violations: list[dict[str, Any]] = results.response["violations"]
    return violations


def format_violations(violations: list[dict[str, Any]]) -> str:
    lines = [f"{len(violations)} accessibility violation(s):"]
    for violation in violations:
        lines.append(
            f"{violation['id']} ({violation['impact']}): "
            f"{violation['help']} - {violation['helpUrl']}"
        )
        for node in violation["nodes"]:
            selector = " ".join(str(part) for part in node["target"])
            lines.append(f"  - {selector}: {node['html']}")
    return "\n".join(lines)


def test_index_has_no_axe_violations(live_server: str, page: Page) -> None:
    response = page.goto(f"{live_server}/")

    assert response is not None
    assert response.status == 200

    violations = run_axe(page)
    assert violations == [], format_violations(violations)


def test_axe_detects_known_violations(page: Page) -> None:
    page.set_content(BROKEN_HTML)

    violations = run_axe(page)
    reported = {violation["id"] for violation in violations}

    expected = {"html-has-lang", "label", "target-size"}
    assert expected <= reported, format_violations(violations)
