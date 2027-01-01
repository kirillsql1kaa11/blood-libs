"""Exercise the new 0.6 catalog through the same deep links and controls as visitors."""
from playwright.sync_api import expect

def check_atelier(browser,base,en):
    page=browser.new_page(viewport={"width":390,"height":800},reduced_motion="reduce")
    errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
    origin=f"{base}/{'en/' if en else ''}gallery/index.html"
    assert page.goto(origin).ok
    expect(page.locator("#atelier")).to_have_attribute("aria-current","true")
    def route(key):
        page.locator("#"+key).click()
        expect(page.locator("#"+key)).to_have_attribute("aria-current","true")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),key
    expect(page.locator("#at-motion")).not_to_be_checked()
    for house in ("Press","Relay","Opal"):
        page.locator("#at-house").select_option(house)
        expect(page.locator(".at-lab")).to_have_attribute("data-house",house)
        page.locator("#at-activate").click()
        expect(page.locator("#snippet")).to_contain_text("."+house)
    page.locator("#at-field").fill('Écho "$5"')
    expect(page.locator("#snippet")).to_contain_text("$$5")
    expect(page.locator(".at-foot output")).to_contain_text("003")
    route("glyphs");page.get_by_role("button",name="Compass",exact=True).click()
    expect(page.locator("#snippet")).to_contain_text(".Compass")
    route("orbitdial");page.locator("#at-dial").press("End");expect(page.get_by_role("slider")).to_have_attribute("aria-valuenow","100")
    route("chapterrail");page.get_by_role("button",name="Compare",exact=True).click();page.get_by_role("button",name="Compare",exact=True).press("ArrowRight")
    expect(page.locator(".at-digit")).to_have_text("Publish")
    route("cues");page.locator(".at-pane>button").click();expect(page.locator(".at-cues")).to_have_attribute("data-open","false")
    route("richblocks");page.get_by_role("button",name="List",exact=True).click();page.get_by_label("List item 1",exact=True).fill("First")
    expect(page.locator("#snippet")).to_contain_text('add_list(["First"')
    page.get_by_role("button",name="Image",exact=True).click();expect(page.get_by_role("img",name="Diagonal signal bands")).to_be_visible()
    expect(page.locator("#snippet")).to_contain_text('\nlet _ = doc.add_image(image,')
    route("seriesplot");page.get_by_role("button",name="+",exact=True).click();expect(page.locator(".at-chart")).not_to_have_attribute("data-window","0:11")
    page.get_by_role("button",name="Echo").click();expect(page.locator("#snippet")).to_contain_text(".Toggle(1)")
    page.get_by_role("button",name="Fit",exact=True).click()
    page.get_by_role("slider",name="End",exact=True).press("ArrowLeft")
    expect(page.locator("#snippet")).to_contain_text(".Extend(10)")
    expect(page.locator(".at-lab")).to_have_attribute("data-motion","false")
    assert not errors,errors
    page.close()
