import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

from gallery_advanced import check_advanced
from gallery_workspace import check_workspace
from gallery_visual05 import check_visual05
from gallery_atelier import check_atelier


class Static(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def check(browser, base, en):
    prefix = "en/" if en else ""
    with browser.new_context(permissions=["clipboard-read", "clipboard-write"]) as ctx:
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        assert page.goto(f"{base}/{prefix}gallery/index.html").ok
        code = page.locator("#snippet")
        def route(key):
            page.locator(f'[data-select="{key}"]').click()
            expect(page.locator(f'[data-select="{key}"]')).to_have_attribute("aria-current", "true")

        expect(page.locator("[data-select]")).to_have_count(61)
        search = page.locator("#g-search")
        search.fill("bui.text_input")
        expect(page.locator("[data-select]:visible")).to_have_count(1)
        search.press("Enter")
        expect(code).to_contain_text("bui.text_input(")
        search.fill("no-result-xxxx")
        expect(page.locator("#g-total")).to_have_text("/ 0")
        search.press("Escape")
        expect(page.locator("[data-select]:visible")).to_have_count(61)
        for appearance in ("Outlined", "Filled", "Plain"):
            page.locator("#gx-variant").select_option(appearance)
            expect(page.locator(".gx-form")).to_have_attribute("data-variant", appearance)
            expect(code).to_contain_text("." + appearance)
        page.locator("#gx-demo-input").fill('Example <x> "test"')
        expect(code).to_contain_text('Example <x> \\"test\\"')
        expect(code.locator("x")).to_have_count(0)
        page.locator("#theme").select_option("light")
        expect(code).to_contain_text("dark: false")

        route("select")
        page.locator("#gx-dropdown").press("ArrowDown")
        expect(page.get_by_role("listbox")).to_be_visible()
        page.get_by_role("option").first.press("ArrowDown")
        page.keyboard.press("Enter")
        expect(code).to_contain_text(".Some(1), false")
        page.locator("#gx-dropdown").click()
        page.keyboard.press("Escape")
        expect(page.get_by_role("listbox")).not_to_be_visible()
        expect(page.locator("#gx-dropdown")).to_be_focused()

        route("checkbox")
        page.locator("#gx-check-state").select_option("Indeterminate")
        assert page.locator("#gx-check").evaluate("n => n.indeterminate")
        expect(code).to_contain_text(".Indeterminate")
        page.locator("#gx-check").click()
        expect(code).to_contain_text(".Checked")

        route("radio")
        radios = page.locator("#preview input[type=radio]")
        radios.first.press("ArrowRight")
        expect(radios.nth(1)).to_be_checked()
        expect(code).to_contain_text(".Some(1)")
        route("slider")
        page.locator("#gx-step").select_option("10")
        page.locator("#gx-zoom").press("End")
        expect(code).to_contain_text("100.0,")
        expect(code).to_contain_text("step: 10.0")

        route("modal")
        page.locator("#gx-position").select_option("Sheet")
        page.locator("#gx-open").click()
        dlg = page.get_by_role("dialog")
        expect(dlg).to_be_visible()
        expect(dlg).to_have_attribute("data-mode", "Sheet")
        expect(code).to_contain_text('"save", true')
        page.keyboard.press("Escape")
        expect(dlg).not_to_be_visible()
        expect(page.locator("#gx-open")).to_be_focused()
        expect(code).to_contain_text('"save", false')
        route("tabs")
        page.locator("#gx-tab-style").select_option("Pill")
        page.get_by_role("tab").first.press("End")
        expect(page.get_by_role("tab").last).to_have_attribute("aria-selected", "true")
        expect(code).to_contain_text("2, .Pill, false")

        route("sidebar")
        page.locator("#gx-position").select_option("Right")
        page.locator("#gx-open").click()
        expect(dlg).to_have_attribute("data-mode", "Right")
        dlg.locator("[data-pos='1']").click()
        expect(dlg).not_to_be_visible()
        expect(page.locator("#preview [role=status]")).to_have_text("Files" if en else "Файлы")
        expect(code).to_contain_text(".Right, false")

        route("drag")
        chip = page.locator(".gx-chip")
        slots = page.locator(".gx-slot")
        chip.drag_to(slots.nth(1))
        expect(slots.nth(1).locator(".gx-chip")).to_have_count(1)
        expect(code).to_contain_text("true, .Across, false")
        chip.press("Enter")
        expect(slots.first.locator(".gx-chip")).to_have_count(1)
        page.locator("#gx-axis").select_option("Down")
        expect(code).to_contain_text("false, .Down, false")
        route("page")
        page.locator("#gx-reduce").check()
        page.locator(".gx-page-nav button").last.click()
        expect(code).to_contain_text('"files", true')
        expect(page.locator(".gx-page")).to_have_attribute("data-page", "files")

        route("loader")
        for kind in ("Dots", "Bars", "PulseRing", "Skeleton", "Sweep", "Spinner"):
            page.locator("#gx-loader").select_option(kind)
            expect(code).to_contain_text("." + kind)
            expect(page.locator(".gx-loader")).to_have_attribute("data-kind", kind)
        page.locator("#gx-size").press("End")
        page.locator("#gx-animate").uncheck()
        expect(code).to_contain_text("size: 64.0, animate: false")
        route("surface")
        for kind in ("Solid", "Gradient", "Glass"):
            page.locator("#gx-material").select_option(kind)
            expect(page.locator(".gx-material")).to_have_attribute("data-material", kind)
        page.locator("#gx-radius").press("Home")
        page.locator("#gx-shadow").press("End")
        expect(code).to_contain_text("kind: .Glass, radius: 0.0, shadow: 1.00")
        assert page.locator(".gx-material").evaluate("n => getComputedStyle(n).borderRadius") == "0px"
        page.locator(".copy").click()
        page.wait_for_function("async () => await navigator.clipboard.readText() === document.querySelector('#snippet').textContent")
        page.locator(".locale").click()
        expect(code).to_contain_text("bui.surface")
        assert page.url.endswith("#surface")
        page.go_back()
        expect(code).to_contain_text("bui.surface")
        page.go_back()
        expect(code).to_contain_text("bui.loader")

        page.emulate_media(reduced_motion="reduce")
        page.set_viewport_size({"width": 360, "height": 730})
        page.reload()
        expect(page.locator("#gx-animate")).not_to_be_checked()
        for key in ("input", "select", "checkbox", "radio", "slider", "modal", "tabs", "sidebar", "drag", "page", "loader", "surface"):
            route(key)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), key
        assert not errors, errors


def main():
    docs = Path(__file__).resolve().parents[1] / "docs"
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Static, directory=docs.parent)) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("GALLERY_CHROMIUM"))
                for en in (False, True):
                    base = f"http://127.0.0.1:{server.server_port}/docs"
                    check(browser, base, en)
                    check_advanced(browser, base, en)
                    check_workspace(browser, base, en)
                    check_visual05(browser, base, en)
                    check_atelier(browser, base, en)
                browser.close()
        finally:
            server.shutdown()
    print("Interactive gallery passed in RU/EN: 61 sections, keyboard controls, snippets, themes, reduced motion and mobile width.")


if __name__ == "__main__":
    main()
