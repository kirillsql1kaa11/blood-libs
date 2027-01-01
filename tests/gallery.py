import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def check_gallery(browser, origin, prefix):
    errors = []
    with browser.new_context(permissions=["clipboard-read", "clipboard-write"]) as context:
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        assert page.goto(f"{origin}/{prefix}").ok
        page.locator('.bar a[href="gallery/index.html"]').click()
        expect(page.locator(".at-pane")).to_be_visible()
        page.locator("#card").click()
        expect(page.locator(".g-ui-card")).to_be_visible()
        page.locator("#g-preset").select_option("2")
        expect(page.locator(".g-ui-card strong")).to_have_text("Archive" if prefix else "Архив")
        page.locator("#theme").select_option("light")
        expect(page.locator("#stage")).to_have_attribute("data-theme", "light")
        expect(page.locator("#snippet")).to_contain_text("bui.card(")

        page.locator("#toggle").click()
        toggle = page.get_by_role("switch")
        expect(toggle).not_to_be_checked()
        toggle.click()
        expect(toggle).to_be_checked()
        expect(page.locator("#snippet")).to_contain_text("true, false, .Toggle")

        page.locator("#primary").click()
        page.locator("#primary-demo").click()
        expect(page.locator("#g-state")).to_contain_text("1")
        page.locator("#g-enabled").uncheck()
        expect(page.locator("#primary-demo")).to_be_disabled()
        expect(page.locator("#snippet")).to_contain_text("false, false, .Export")

        page.locator("#progress").click()
        page.locator("#g-value").press("Home")
        expect(page.get_by_role("progressbar")).to_have_attribute("aria-valuenow", "0")
        page.locator("#g-value").press("End")
        page.locator("#g-width").press("Home")
        expect(page.locator("#snippet")).to_contain_text("1.00, 80.0, false")
        page.locator("button.copy").click()
        page.wait_for_function(
            "async () => await navigator.clipboard.readText() === document.querySelector('#snippet').textContent"
        )
        page.locator(".locale").click()
        expect(page.get_by_role("progressbar")).to_be_visible()
        assert page.url.endswith("#progress"), page.url
        expect(page.locator("html")).to_have_attribute("lang", "ru" if prefix else "en")
    assert not errors, errors


def main():
    docs = Path(__file__).resolve().parents[1] / "docs"
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=docs)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("GALLERY_CHROMIUM"))
                for prefix in ("", "en/"):
                    check_gallery(browser, f"http://127.0.0.1:{server.server_port}", prefix)
                browser.close()
        finally:
            server.shutdown()
    print("Both galleries passed: four component states, API snippets, copy and localized deep links.")


if __name__ == "__main__":
    main()
