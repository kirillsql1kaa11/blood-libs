"""Compile the code actually shown by each gallery route in both locales.

Run from the checkout with Playwright/Chromium and the pinned Blood toolchain.
The temporary workspace contains only a copy of the UI library and a consumer.
"""

import os
import re
import shutil
import subprocess
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def examples(base):
    items = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("GALLERY_CHROMIUM"))
        for lang in ("ru", "en"):
            page = browser.new_page()
            url = base + ("/en" if lang == "en" else "") + "/gallery/index.html"
            assert page.goto(url).ok
            keys = page.locator("[data-select]").evaluate_all("(nodes) => nodes.map(n => n.dataset.select)")
            assert len(keys) == len(set(keys)) == 61
            for key in keys:
                page.locator(f'[data-select="{key}"]').click()
                if key == "searchbar":
                    # A typed value is data, not a Blood interpolation or a code token.
                    page.locator("#ga-query").fill('Price $5 / \"поиск\"')
                if key == "richblocks":
                    page.get_by_role("button", name="Image", exact=True).click()
                snippet = page.locator("#snippet").inner_text()
                # Two original demo snippets carry their own example enum; below they
                # share an equivalent enum with the other view fragments.
                snippet = re.sub(r'^@derive\(Copy, Eq\) enum Msg \{ (Toggle|Export) \}\s*', '', snippet)
                assert snippet and "bui." in snippet, key
                items.append((lang, key, snippet))
            page.close()
        browser.close()
    return items


def locked(path):
    return {name: (commit, digest) for name, commit, digest in re.findall(
        r'LockedDep\s*\{\s*name:\s*"([^"]+)".*?commit:\s*"([a-f0-9]{40})".*?hash:\s*"(blake3:[a-f0-9]{64})"',
        path.read_text(encoding="utf-8"), flags=re.S)}


def main():
    root = Path(__file__).resolve().parents[1]
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=root / "docs")) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            views = examples(f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
    manifest = 'Package { name:"sample", deps:[Dep { name:"bui", allow_ffi:true }, Dep { name:"ui", source:.Blood, allow_ffi:true, allow_callbacks:["blood_ui_live_relayout_cb"] }] }'
    header = """namespace sample

enum Msg {
    Toggle, Export, Edit { value: str }, Pick(u64), Slide(f32), ToggleDrafts, ToggleMenu,
    Close, Open, Save, Transfer, Clear, Preview, Date(bui.CalendarDate), Color(bui.RgbEdit),
    Sort(bui.TableSort), Query(str), Grid(bui.GridEdit), Tree(bui.TreeEdit),
    Range(bui.RangeEdit), Time(bui.ClockTime), Dismiss(u64), Dock(bui.DockAction), Editor(bui.EditorAction),
    Gesture(bui.ButtonGesture), Rich(bui.RichAction), ChartEdit(bui.ChartAction), Updater(bui.UpdaterAction), Block(bui.BlockEdit), Series(bui.PlotEdit)
}

"""
    with tempfile.TemporaryDirectory(prefix="blood-gallery-snippets-") as tmp:
        workspace = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=workspace, check=True)
        shutil.copytree(root / "blood-ui", workspace / "bui", ignore=shutil.ignore_patterns("out", ".blood", ".git", "package.lock"))
        (workspace / "workspace.blood").write_text('Workspace { members:["bui","sample"] }\n', encoding="utf-8")
        sample = workspace / "sample"
        sample.mkdir()
        (sample / "package.blood").write_text(manifest + "\n", encoding="utf-8")
        def definition(lang, key, snippet):
            if key == "richblocks":
                return f"pub fn view_{lang}_{key}(mut v: ui.View<Msg>, image: ui.ImageId) {{\n{snippet}\n}}"
            if key == "multiwindow":
                return f"pub fn windows_{lang}() needs {{ui.WindowHost}} {{\n{snippet}\n}}"
            return f"pub fn view_{lang}_{key}(mut v: ui.View<Msg>) {{\n{snippet}\n}}"
        source = header + "\n\n".join(definition(lang,key,snippet) for lang,key,snippet in views)
        (sample / "gallery.blood").write_text(source + "\n", encoding="utf-8")
        subprocess.run(["blood", "pkg", "lock"], cwd=workspace, check=True)
        reviewed = locked(root / "package.lock")
        resolved = locked(workspace / "package.lock")
        if "ui" not in resolved:
            raise RuntimeError("The package resolver did not lock the native UI dependency")
        for dep, value in resolved.items():
            if reviewed.get(dep) != value:
                raise RuntimeError(f"Unreviewed dependency for gallery snippets: {dep}")
        subprocess.run(["blood", "pkg", "fetch", "--frozen"], cwd=workspace, check=True)
        subprocess.run(["blood", "check", "--frozen"], cwd=workspace, check=True)
    print(f"Compiled all {len(views)} live RU/EN gallery snippets with Blood.")


if __name__ == "__main__":
    main()
