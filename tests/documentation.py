"""Check docs via real navigation under a GitHub Pages project subpath."""
import os
import subprocess
import sys
import tempfile
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect,sync_playwright

PACKAGES = "docx notify ui xlsx tray clipboard gamepad updater sysinfo shortcut capture ipc display gdi geoip".split()
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*_): pass

def check(browser,url,lang):
    errors=[]
    with browser.new_context(permissions=["clipboard-read","clipboard-write"],viewport={"width":1440,"height":900}) as context:
        page=context.new_page()
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.on("response",lambda r: errors.append(f"{r.status} {r.url}") if r.status>=400 else None)
        assert page.goto(url).ok
        expect(page.locator("html")).to_have_attribute("lang",lang)
        expect(page.locator(".registry .pkg")).to_have_count(15)
        assert not page.locator("pre code").count(), "Home must not render all library guides"
        page.locator("#search").fill("xlsx");expect(page.locator(".pkg:visible")).to_have_count(1)
        page.locator("#search").fill("not-a-blood-library");expect(page.locator("#nomatch")).to_be_visible()
        page.locator("#search").fill("");page.locator("#group").select_option("office");expect(page.locator(".pkg:visible")).to_have_count(2)
        page.locator("#group").select_option("")
        for slug in PACKAGES:
            page.locator(f'a.pkg[href="packages/{slug}/"]').click()
            assert page.url==url+"packages/"+slug+"/"
            expect(page.locator(".bookcontent h1").first).to_have_text("blood-"+slug)
            expect(page.locator(".booktabs a[aria-current=page]")).to_have_count(1)
            btn=page.locator("button.copy").first
            s=page.locator("pre code").first.text_content()
            btn.click();page.wait_for_function("async v => (await navigator.clipboard.readText()) === v",arg=s)
            page.locator(".booktabs a").last.click()
            assert page.url==url+"packages/"+slug+"/changes/"
            ids=page.locator(".releasecard").evaluate_all("(els)=>els.map(e=>e.id)")
            assert ids and all(i.startswith("blood-"+slug+"-v") for i in ids)
            alternate=page.locator("a.locale");alternate.click()
            expect(page.locator("html")).to_have_attribute("lang","en" if lang=="ru" else "ru")
            assert page.url.endswith("/packages/"+slug+"/changes/")
            page.locator(".locale").click()
            page.locator(".crumb a").click()
            assert page.url==url+"#packages"
        # Users opening existing readme/bookmarks get a real route. Guide works without JS too.
        for old,new in (("bui","packages/ui/"),("ipc","packages/ipc/"),("demo","guide/demo/"),("start","guide/start/"),("build","guide/build/")):
            page.goto(url+"index.html#"+old);page.wait_for_url(url+new)
        for route in ("","packages/ui/","packages/ipc/changes/","guide/start/"):
            page.set_viewport_size({"width":390,"height":844});page.goto(url+route)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),page.url
        assert not errors,errors
    with browser.new_context(java_script_enabled=False) as ctx:
        page=ctx.new_page();page.goto(url);page.locator('a.pkg[href="packages/ipc/"]').click()
        expect(page.locator('section#ipc h1')).to_have_text("blood-ipc")

def main():
    root=Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable,str(root/"scripts/docs/handbook.py"),"--check"],check=True)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(root/"docs",Path(tmp)/"blood-libs")
        with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=tmp)) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(executable_path=os.getenv("GALLERY_CHROMIUM"))
                    for lang,suffix in (("ru",""),("en","en/")): check(browser,f"http://127.0.0.1:{server.server_port}/blood-libs/"+suffix,lang)
                    browser.close()
            finally: server.shutdown()
    print("Bilingual catalog, 30 documentation pages + 30 package histories, real navigation, filtering, copy, old links, no JS and mobile passed.")
if __name__=="__main__":main()
