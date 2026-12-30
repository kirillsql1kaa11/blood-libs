"""Interactive behavior of all 0.5 gallery routes in both locales."""
from playwright.sync_api import expect

def check_visual05(browser,base,en):
    page=browser.new_page(viewport={"width":390,"height":740})
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    assert page.goto(f"{base}/{'en/' if en else ''}gallery/index.html").ok
    code=page.locator("#snippet")
    def route(key):
        page.locator(f'[data-select="{key}"]').click()
        expect(page.locator(f'[data-select="{key}"]')).to_have_attribute("aria-current","true")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),key
    def tile(look):
        return page.locator(f'.gv-tile[data-look="{look}"]')
    for key in ("visualbutton","visualinput","visualcard","visualtoggle","visualcheck","visualradio","visualdropdown","visualslider","visualloader"):
        route(key)
        expect(page.locator(".gv-tile")).to_have_count(4)
        for look in ("Flat","Depth","Glass","Soft"):
            page.locator("#gv-look").select_option(look)
            expect(code).to_contain_text("."+look)
            expect(tile(look)).to_have_attribute("data-code","true")
        if key=="visualbutton":
            expect(tile("Depth").locator("button")).to_be_visible()
            depth=tile("Depth").locator("button")
            assert depth.evaluate("n => getComputedStyle(n).boxShadow") != "none"
            depth.click();expect(tile("Depth").locator("small")).to_contain_text("1")
            expect(code).to_contain_text(".Depth")
            page.locator("#gv-motion").uncheck();expect(page.locator(".gv-grid")).to_have_attribute("data-motion","false")
        if key=="visualinput":
            f=tile("Glass").locator("input");f.fill('Ёлка "$5"');expect(code).to_contain_text('$$5')
        if key=="visualtoggle":
            sw=tile("Soft").get_by_role("switch");sw.click();expect(sw).to_have_attribute("aria-checked","true")
        if key=="visualcheck":
            ch=tile("Depth").get_by_role("checkbox");ch.click();ch.click();expect(ch).to_have_attribute("aria-checked","mixed")
            expect(code).to_contain_text(".Indeterminate")
        if key=="visualradio":
            b=tile("Glass").get_by_role("radio").nth(1);b.click();expect(b).to_have_attribute("aria-checked","true");b.press("ArrowRight");expect(code).to_contain_text(".Some(2)")
        if key=="visualdropdown":
            tr=tile("Flat").locator(".gv-trigger");tr.click();expect(tr).to_have_attribute("aria-expanded","true")
            tile("Flat").get_by_role("option").nth(2).click();expect(tr).to_have_attribute("aria-expanded","false");expect(code).to_contain_text(".Some(2)")
            tr.click();tr.press("Escape");expect(tr).to_have_attribute("aria-expanded","false")
        if key=="visualslider":
            s=tile("Soft").locator("input[type=range]");s.press("End");expect(code).to_contain_text("100.0")
        if key=="visualloader":
            for face in ("Minimal","Orbit","Blocks","Panel"):
                expect(page.locator(f'.gv-spinner[data-face="{face}"]')).to_have_count(1)
    route("richtext")
    rich=page.locator(".gv-rich");rich.focus()
    page.evaluate("""() => {let e=document.querySelector('.gv-rich');let r=document.createRange();r.selectNodeContents(e);let s=getSelection();s.removeAllRanges();s.addRange(r)}""")
    page.get_by_role("button",name="Bold" if en else "Жирный").click()
    assert rich.evaluate("n=>!!n.querySelector('b,strong') || n.innerHTML.includes('font-weight')")
    expect(code).to_contain_text("bui.rich_text_editor")
    route("charts");page.locator("#gv-chart-kind").select_option("Pie");expect(page.locator(".gv-pie")).to_be_visible()
    page.locator(".gv-toolbar button").nth(2).click();val=page.locator("#gv-chart-value");val.fill("42");val.press("Tab")
    expect(code).to_contain_text("42.0");expect(code).to_contain_text(".Select(2)")
    route("multiwindow");page.locator(".gv-window").first.locator("button").last.click();expect(page.locator(".gv-window").nth(1)).to_be_visible()
    page.locator(".gv-window").nth(1).locator("button").first.click();expect(page.locator(".gv-window").first.locator("output")).to_have_text("0")
    expect(page.locator(".gv-window").nth(1).locator("output")).to_have_text("1");expect(code).to_contain_text("bui.WindowDeck.open")
    route("updater")
    page.get_by_role("button",name="Check",exact=True).click()
    page.locator(".gv-update button").nth(2).click()
    page.get_by_role("button",name="Download",exact=True).click()
    for _ in range(4): page.locator(".gv-update button").nth(3).click()
    expect(code).to_contain_text("verified:true");expect(code).to_contain_text("status:.Ready")
    page.get_by_role("button",name="Review & apply").click();expect(code).to_contain_text("confirm_apply:true")
    page.get_by_role("button",name="Confirm apply").click();expect(code).to_contain_text("status:.Applying")
    assert not errors,errors
    page.close()
