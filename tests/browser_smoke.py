"""Opens the built page in a real browser, in both languages and three sizes.

python tests/browser_smoke.py dist
"""

from __future__ import annotations

import functools
import http.server
import json
import sys
import threading
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

SIZES = ((360, 740), (820, 1100), (1440, 900))


def serve(folder: Path) -> str:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_: object) -> None:
            pass

    handler = functools.partial(Quiet, directory=str(folder))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/"


def walk(page: Page, address: str, queue: int) -> None:
    page.goto(address, wait_until="networkidle")
    now = page.locator("#now b")
    assert str(queue) in now.inner_text(), now.inner_text()
    assert page.locator(".found circle").count() > queue
    assert page.locator("#held-all button").count() == 19
    assert page.locator("#traffic .dot").count() > 200
    wide = page.evaluate("document.documentElement.scrollWidth - innerWidth")
    assert wide <= 0, f"the page is {wide} pixels too wide"

    page.locator("#mark").click()
    assert page.locator(".found.a").is_visible()
    page.locator("#next").click()
    later = now.inner_text()
    assert str(queue) not in later
    page.locator("#back").click()
    assert str(queue) in now.inner_text()
    page.locator("#day").focus()
    page.keyboard.press("ArrowRight")
    assert now.inner_text() == later
    page.locator('input[value="lakes"]').check()
    page.wait_for_function("document.querySelector('#now').textContent.length > 0")
    page.locator("#all").click()
    assert page.locator("#all").get_attribute("aria-pressed") == "true"
    page.locator("#held-all button").last.click()
    assert "2021" in page.locator("#held-big figcaption").inner_text()
    page.locator("details summary").click()
    assert page.locator("#years tbody tr").count() >= 10


def main() -> None:
    folder = Path(sys.argv[1])
    chart = json.loads((folder / "data" / "anchorage.json").read_text("utf-8"))
    queue = len(chart["ships"][chart["days"].index("2021-03-29")]) // 4
    address = serve(folder)
    with sync_playwright() as play:
        browser = play.chromium.launch(channel="chrome")
        for path in ("", "ar/"):
            for width, height in SIZES:
                page = browser.new_page(viewport={"width": width, "height": height})
                wrong: list[str] = []
                page.on("pageerror", lambda e, w=wrong: w.append(str(e)))
                page.on(
                    "console", lambda m, w=wrong: w.append(m.text) if m.type == "error" else None
                )
                page.on("requestfailed", lambda r, w=wrong: w.append(r.url))
                walk(page, address + path, queue)
                assert not wrong, wrong
                page.close()
                print(f"/{path} at {width} pixels: fine")
        browser.close()


if __name__ == "__main__":
    main()
