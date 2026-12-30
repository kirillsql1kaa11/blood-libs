from playwright.sync_api import expect


ADVANCED = ("context", "tooltip", "calendar", "color", "table", "searchbar",
            "identity", "accordion", "skeleton", "palette", "toolbar", "appearance")


def check_advanced(browser, base, en):
    prefix = "en/" if en else ""
    with browser.new_context(permissions=["clipboard-read", "clipboard-write"]) as ctx:
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        assert page.goto(f"{base}/{prefix}gallery/index.html#context").ok
        panel = page.locator("#preview")
        code = page.locator("#snippet")

        def route(key):
            page.locator(f'[data-select="{key}"]').click()
            expect(page.locator(f'[data-select="{key}"]')).to_have_attribute("aria-current", "true")

        trigger = panel.get_by_role("button").first
        trigger.press("Shift+F10")
        menu = panel.get_by_role("menu")
        expect(menu).to_be_visible()
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        expect(menu).to_be_hidden()
        expect(trigger).to_be_focused()
        expect(panel.get_by_role("status")).to_contain_text("Duplicate" if en else "Дублировать")
        trigger.click(button="right")
        expect(menu).to_be_visible()
        page.keyboard.press("Escape")
        expect(menu).to_be_hidden()

        route("tooltip")
        tip = panel.get_by_role("tooltip")
        trigger.hover()
        expect(tip).to_be_visible()
        trigger.click()
        page.locator("#g-title").hover()
        page.locator("#g-title").focus()
        expect(tip).to_be_visible()
        expect(code).to_contain_text("true, true, .Toggle")
        trigger.press("Escape")
        expect(tip).to_be_hidden()

        route("calendar")
        panel.locator('[data-day="31"]').click()
        nxt = panel.get_by_role("button", name="Next month" if en else "Следующий месяц")
        nxt.click()
        expect(code).to_contain_text("year: 2027, month: 1, day: 31")
        nxt.click()
        expect(code).to_contain_text("month: 2, day: 28")
        panel.locator('[aria-pressed=true]').press("ArrowRight")
        expect(code).to_contain_text("month: 3, day: 1")
        expect(panel.locator('[data-day="1"]')).to_be_focused()

        route("color")
        panel.locator("#ga-color-R").press("End")
        panel.locator("#ga-color-B").press("Home")
        expect(panel.locator(".ga-hex")).to_have_text("#FF1E00")
        expect(code).to_contain_text("r: 255, g: 30, b: 0")

        route("table")
        panel.locator("th button").nth(1).click()
        expect(panel.locator("th").nth(1)).to_have_attribute("aria-sort", "ascending")
        expect(panel.locator("tbody tr").first).to_contain_text("blood-gamepad")
        rows = panel.locator("tbody tr td:first-child").all_text_contents()
        assert rows.index("blood-xlsx") < rows.index("blood-docx"), rows
        panel.locator("th button").nth(1).click()
        expect(panel.locator("tbody tr").first).to_contain_text("blood-ui")
        expect(code).to_contain_text("column: 1, descending: true")

        route("searchbar")
        qry = panel.get_by_role("searchbox")
        qry.fill("DOC")
        expect(panel.locator("li")).to_have_text(["blood-docx"])
        qry.fill('bad <img> "query"')
        expect(panel.locator("li")).to_have_count(0)
        expect(code.locator("img")).to_have_count(0)
        expect(code).to_contain_text(r'bad <img> \"query\"')
        qry.fill('Price: $5')
        expect(code).to_contain_text('Price: $$5')
        panel.locator("button").click()
        expect(qry).to_have_value("")
        expect(panel.locator("li")).to_have_count(8)

        route("identity")
        page.locator("#ga-shape").select_option("Rounded")
        for tone in ["Neutral", "Accent", "Ok", "Warn", "Danger", "Link"]:
            page.locator("#ga-tone").select_option(tone)
            expect(panel.locator(".ga-badge")).to_have_attribute("data-tone", tone)
            expect(code).to_contain_text("." + tone)
        expect(code).to_contain_text(".Rounded")

        route("accordion")
        trigger.press("Enter")
        expect(panel.locator(".ga-acc-body")).to_be_visible()
        expect(trigger).to_have_attribute("aria-expanded", "true")
        trigger.click()
        expect(panel.locator(".ga-acc-body")).to_be_hidden()

        route("skeleton")
        page.locator("#ga-layout").select_option("Profile")
        expect(panel.locator(".ga-sk")).to_have_attribute("aria-busy", "true")
        page.locator("#ga-loading").uncheck()
        expect(panel.locator(".ga-sk-result")).to_be_visible()
        expect(panel.locator(".ga-sk")).to_have_attribute("aria-busy", "false")
        expect(code).to_contain_text(".Profile")

        route("palette")
        page.keyboard.press("Control+k")
        dialog = page.get_by_role("dialog")
        expect(dialog).to_be_visible()
        combobox = dialog.get_by_role("combobox")
        expect(combobox).to_be_focused()
        combobox.fill("theme" if en else "тему")
        expect(dialog.get_by_role("option")).to_have_count(1)
        combobox.press("Enter")
        expect(dialog).to_be_hidden()
        expect(panel.get_by_role("status")).to_contain_text("Switch theme" if en else "Сменить тему")
        trigger.click()
        combobox.fill("no-result")
        combobox.press("Enter")
        expect(dialog).to_be_visible()
        combobox.press("Escape")
        expect(dialog).to_be_hidden()
        expect(trigger).to_be_focused()

        route("toolbar")
        tools = panel.get_by_role("toolbar").get_by_role("button")
        tools.first.press("End")
        expect(tools.last).to_have_attribute("aria-pressed", "true")
        expect(code).to_contain_text(".Some(2)")
        assert page.locator("dialog").count() == 0

        route("appearance")
        page.locator("#theme").select_option("system")
        page.emulate_media(color_scheme="light")
        expect(page.locator("#stage")).to_have_attribute("data-theme", "light")
        expect(code).to_contain_text("mode: .System")
        expect(code).to_contain_text("dark: .Some(false)")
        page.emulate_media(color_scheme="dark")
        expect(page.locator("#stage")).to_have_attribute("data-theme", "dark")
        page.locator("#ga-accent").select_option("#4397c9")
        page.locator("#ga-radius").press("End")
        page.locator("#ga-reduced").check()
        expect(code).to_contain_text("0x4397c9u32")
        expect(code).to_contain_text("radius: 24.0, reduce_motion: true")
        trigger.click()
        expect(panel.get_by_role("status")).to_contain_text("1")
        assert trigger.evaluate("node => node.getAnimations().length") == 0
        page.locator("button.copy").click()
        page.wait_for_function("async () => await navigator.clipboard.readText() === document.querySelector('#snippet').textContent")
        route("loader")
        expect(code).to_contain_text("animate: false")
        route("page")
        expect(code).to_contain_text('"overview", true')
        route("appearance")
        page.locator(".locale").click()
        expect(code).to_contain_text("bui.motion_button")
        assert page.url.endswith("#appearance")

        page.emulate_media(reduced_motion="reduce")
        page.set_viewport_size({"width": 360, "height": 740})
        for key in ADVANCED:
            route(key)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), key
        expect(page.locator("#ga-reduced")).to_be_checked()
        expect(page.locator("#ga-reduced")).to_be_disabled()
        assert not errors, errors
