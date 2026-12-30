import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

PACKAGES = ("docx", "notify", "bui", "xlsx", "tray", "clipboard", "gamepad", "updater", "sysinfo", "shortcut", "capture", "ipc", "display", "gdi", "geoip")


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def check(browser, url, lang):
    errors = []
    with browser.new_context(permissions=["clipboard-read", "clipboard-write"], viewport={"width": 1440, "height": 900}) as context:
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        assert page.goto(url).ok
        expect(page.locator("html")).to_have_attribute("lang", lang)
        expect(page.locator(".registry .pkg")).to_have_count(len(PACKAGES))
        for key in PACKAGES:
            page.locator(f'.registry a[href="#{key}"]').click()
            expect(page.locator(f"section#{key} h2")).to_be_visible()
            assert page.url.endswith(f"#{key}")
        for key in PACKAGES[3:]:
            section = page.locator(f"section#{key}")
            code = section.locator("pre code").first
            section.locator("button.copy").first.click()
            expected = code.text_content()
            page.wait_for_function("async value => (await navigator.clipboard.readText()) === value", arg=expected)
            assert section.locator('a[href*="/releases/tag/"]').count() == 1
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert not errors, errors


def main():
    docs = Path(__file__).resolve().parents[1] / "docs"
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=docs)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("GALLERY_CHROMIUM"))
                for lang, suffix in (("ru", ""), ("en", "en/")):
                    check(browser, f"http://127.0.0.1:{server.server_port}/{suffix}", lang)
                browser.close()
        finally:
            server.shutdown()
    print("Both documentation languages: fifteen package links, native examples, copy, responsive width.")


if __name__ == "__main__":
    main()
