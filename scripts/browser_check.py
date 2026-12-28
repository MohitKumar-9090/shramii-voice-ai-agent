"""Exercise a disposable demo with Chrome. Use only on fictional records."""

import sys

from playwright.sync_api import expect, sync_playwright

url = sys.argv[1]
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1366, "height": 900})
    page.set_default_timeout(20000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(url)

    def btn(name):
        return page.get_by_role("button", name=name, exact=True)

    def nav(name):
        page.locator("nav").get_by_text(name, exact=True).click()

    def enter(text):
        page.get_by_label("Customer reply").fill(text)
        btn("Send reply").click()
        expect(page.locator(".customer").last).to_have_text(text)

    def check():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
            page.url
        )

    expect(page.locator(".metrics")).to_be_visible()
    check()
    page.locator(".metrics button").filter(has_text="Pending").click()
    expect(page.get_by_label("Filter visits")).to_have_value("pending")
    expect(page.locator(".customerrow")).to_have_count(10)
    nav("Overview")
    btn("Full schedule").click()
    page.get_by_label("Service day").select_option(index=1)
    expect(page.locator(".blank")).to_have_count(12)
    page.get_by_label("Service day").select_option(index=0)
    page.locator(".booking").first.click()
    btn("Start call").click()
    expect(page.locator(".reply").last).to_contain_text("Press 1")
    btn("7").click()
    expect(page.locator(".reply").last).to_contain_text("Invalid")
    page.locator(".keys button").first.click()
    expect(page.locator(".reply").last).to_contain_text("Please share")
    enter("एसी ठंडा नहीं कर रहा, मंदिर के पास, कल सुबह 9 बजे")
    expect(page.locator(".reply").last).to_contain_text("confirmed")
    enter("How much is the inspection fee?")
    expect(page.locator(".reply").last).to_contain_text("299")
    if btn("Read last reply").count():
        btn("Read last reply").click()
    page.locator("#caller").select_option("2")
    page.locator(".keys button").nth(2).click()
    expect(page.locator(".reply").last).to_contain_text("Please share")
    enter("Tomorrow at 11 am")
    expect(page.locator(".reply").last).to_contain_text("16:00")
    enter("Fridge not cooling, near Green Park, tomorrow 4 pm")
    expect(page.locator(".reply").last).to_contain_text("rescheduled")
    page.locator("#caller").select_option("3")
    page.locator(".keys button").nth(1).click()
    expect(page.locator(".reply").last).to_contain_text("cancelled")
    page.locator("#caller").select_option("4")
    page.get_by_text("No answer · 0/3").click()
    expect(page.locator(".reply").last).to_contain_text("No answer")
    enter("How much will the repair cost?")
    expect(page.locator(".reply").last).to_contain_text("coordinator")
    page.locator("nav").get_by_text("Human review").click()
    page.get_by_label("Resolution").first.fill(
        "Coordinator will inspect before quoting."
    )
    btn("Resolve").first.click()
    expect(page.get_by_label("Resolution")).to_have_count(0)
    btn("Resolved").click()
    expect(page.get_by_text("Coordinator will inspect before quoting.")).to_be_visible()
    nav("Overview")
    page.locator(".metrics button").filter(has_text="Confirmed").click()
    expect(page.get_by_label("Filter visits")).to_have_value("confirmed")
    expect(page.locator(".customerrow")).to_have_count(1)
    nav("Overview")
    nav("Customers")
    page.get_by_label("Find customer").fill("Aanya")
    expect(page.locator(".customerrow")).to_have_count(1)
    page.get_by_label("Filter visits").select_option("confirmed")
    page.locator(".customerrow").first.click()
    page.locator("#caller").select_option("5")
    enter("Do not call me again.")
    expect(btn("Start call")).to_be_disabled()
    nav("Agent workflow")
    expect(page.locator(".node.ran").first).to_be_visible()
    page.get_by_label("Choose turn").select_option(index=1)
    nav("Knowledge base")
    page.get_by_label("Policy search").fill("inspection")
    btn("Search").click()
    expect(page.locator(".kb .source")).to_have_count(1)
    btn("All").click()
    expect(page.locator(".kb .source")).to_have_count(10)
    nav("Test center")
    btn("Run").first.click()
    expect(page.get_by_text("Actual · invalid")).to_be_visible()
    btn("Run all eight").click()
    expect(page.get_by_text("8 / 8 passed")).to_be_visible()
    page.locator("summary").last.click()
    for width in [360, 390, 768, 1024, 1280]:
        page.set_viewport_size({"width": width, "height": 850})
        for dest in [
            "overview",
            "customers",
            "call-simulator",
            "schedule",
            "human-review",
            "agent-workflow",
            "knowledge-base",
            "test-center",
        ]:
            page.evaluate("d=>location.hash=d", dest)
            page.wait_for_timeout(140)
            check()
    page.set_viewport_size({"width": 390, "height": 850})
    btn("Open menu").click()
    btn("Close menu").click()
    reset = btn("Reset demo")
    if reset.count():
        reset.click()
        nav_button = btn("Open menu")
        nav_button.click()
        nav("Overview")
        expect(
            page.locator(".metrics button").filter(has_text="Pending")
        ).to_contain_text("10")
    else:
        btn("Refresh board").click()
    assert not errors, errors
    print(
        "PASS: 8 screens, 5 widths, booking actions, Hindi, RAG, review resolution, workflow, tests. No console errors."
    )
    browser.close()
