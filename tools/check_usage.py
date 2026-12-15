"""Run an opt-in smoke test against the four public sites. Mark every request as a probe."""
from pathlib import Path
import traceback
import sys
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect


def check_privacy(page, box):
    # A second click at the same position must close Privacy, never change consent.
    summary = box.locator("summary")
    summary.evaluate("e => e.scrollIntoView({block:'center',behavior:'instant'})")
    # Late images can change the document height on the first scroll to the footer.
    page.wait_for_timeout(450)
    summary.evaluate("e => e.scrollIntoView({block:'center',behavior:'instant'})")
    page.wait_for_timeout(100)
    rect = summary.bounding_box()
    point = (rect["x"] + rect["width"] / 2, rect["y"] + rect["height"] / 2)
    page.mouse.click(*point)
    expect(box.locator("p")).to_be_visible()
    assert box.evaluate("e => e.scrollWidth <= e.clientWidth + 1")
    assert summary.evaluate("(e, pos) => document.elementFromPoint(...pos) === e", point)
    page.mouse.click(*point)
    expect(box.locator("p")).to_be_hidden()


def check(browser, out, site, path, selector, event, width):
    name = site or "landing"
    origin = "https://" + (site + "." if site else "") + "blinkneuron.eu"
    url = origin + path
    context = browser.new_context(
        viewport={"width": width, "height": 900}, reduced_motion="reduce",
        user_agent="Mozilla/5.0 (compatible; bn-probe/1.0)", color_scheme="light" if width < 600 else "dark",
    )
    requests, responses, errors = [], [], []
    context.on("request", lambda r: requests.append(r) if "/_usage" in r.url else None)
    context.on("response", lambda r: responses.append(r) if "/_usage" in r.url else None)
    page = context.new_page()
    page.set_default_timeout(6500)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url, wait_until="load")
    box = page.locator("[data-usage]")
    expect(box).to_be_visible()
    yes, no = box.locator("button").all()
    expect(yes).to_be_visible()
    expect(no).to_be_visible()
    if not site:
        page.locator('[data-lang="pl"]').click()
        expect(yes).to_have_text("Zezwól")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if site == "kvasir" and path == "/":
        page.locator("[data-jump]").first.wait_for()
    box.evaluate("e => e.scrollIntoView({block:'center',behavior:'instant'})")
    page.wait_for_timeout(350)
    page.screenshot(path=out / f"{name}-{width}.png")
    assert not box.evaluate("e => e.closest('footer') !== null")
    check_privacy(page, box)
    if selector:
        page.locator(selector).first.click()
    assert not requests
    no.click()
    expect(page.locator("footer [data-usage]")).to_be_visible()
    expect(page.locator(".bn-saved")).to_be_visible()
    page.reload()
    expect(page.locator(".bn-saved")).to_be_hidden()
    expect(page.locator("footer [data-usage]")).to_be_visible()
    check_privacy(page, box)
    expect(yes).to_be_visible()
    expect(no).to_be_hidden()
    assert not requests
    with page.expect_response("**/_usage?*.view") as first:
        yes.click()
    assert first.value.status == 204
    expect(no).to_be_visible()
    expect(yes).to_be_hidden()
    check_privacy(page, box)
    expect(no).to_be_visible()
    page.screenshot(path=out / f"{name}-{width}-footer.png")
    if selector:
        with page.expect_response("**/_usage?*." + event) as action:
            page.locator(selector).first.click()
        assert action.value.status == 204
        page.locator(selector).first.click()
        page.wait_for_timeout(250)
        assert sum(r.url.endswith("." + event) for r in requests) == 1
    if site == "kvasir" and path == "/":
        with page.expect_response("**/_usage?*.model_selected"):
            page.locator("[data-jump]").first.click()
        page.wait_for_timeout(400)
        assert any(".first_" in r.url for r in requests)
        assert any(".recommendation_opened" in r.url for r in requests)
        with page.expect_response("**/_usage?*.history_opened"):
            page.locator("#history-fold > summary").click()
        page.wait_for_timeout(16000)
        assert any(".focus_15" in r.url for r in requests)
    if path == "/":
        second = context.new_page()
        with second.expect_response("**/_usage?*.view"):
            second.goto(url)
        second.locator("[data-usage] button:visible").click()
        expect(yes).to_be_visible()
        page.bring_to_front()
    else:
        no.click()
    expect(no).to_be_hidden()
    page.wait_for_timeout(250)
    before = len(requests)
    if selector:
        page.locator(selector).first.click()
    page.reload()
    expect(yes).to_be_visible()
    expect(no).to_be_hidden()
    page.wait_for_timeout(350)
    assert len(requests) == before
    assert len(responses) == before and all(r.status == 204 for r in responses)
    for r in requests:
        assert r.method == "POST" and not r.post_data and "cookie" not in r.all_headers()
        assert r.headers.get("referer", origin + "/") == origin + "/"
        assert urlsplit(r.url).query.startswith(name + ".")
    assert not errors, errors
    print(name, path, width, "PASS", [urlsplit(r.url).query.split(".")[-1] for r in requests], flush=True)
    context.close()


def check_boundaries(browser):
    context = browser.new_context(user_agent="bn-probe/1.0", reduced_motion="reduce")
    page = context.new_page()
    page.set_default_timeout(6500)
    events = []
    context.on("request", lambda r: events.append(r.url) if "/_usage" in r.url else None)
    page.goto("https://blinkneuron.eu/")
    with page.expect_response("**/_usage?*.view"):
        page.locator("[data-usage] button").first.click()
    for path in ["ulam/privacy/", "dock/privacy/", "harpa/privacy/"]:
        page.goto("https://blinkneuron.eu/" + path)
        assert not page.locator("[data-usage],script[src*='usage.js']").count()
    page.goto("https://kvasir.blinkneuron.eu/")
    box = page.locator("[data-usage]")
    expect(box.locator("button:visible")).to_have_count(2)
    assert len(events) == 1
    page.evaluate("""localStorage.setItem("bn.usage.v1", JSON.stringify({allow:true,until:Date.now()-1}))""")
    page.reload()
    expect(box.locator("button:visible")).to_have_count(2)
    page.add_init_script("""Object.defineProperty(window, 'localStorage', {
        get() { throw new DOMException('Denied', 'SecurityError') }
    })""")
    page.reload()
    box.locator("button").first.click()
    expect(box).to_contain_text("Cannot save")
    page.locator("#tab-budget").click()
    assert len(events) == 1
    context.close()
    print("PASS policy exclusions, per-origin consent, expired and blocked storage", flush=True)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    failed = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for test in [
            ("", "/", "[data-carousel-dir=next]", "slide_clicked", 390),
            ("", "/workshop/", ".filter-btn[data-filter=public]", "project_filter", 1440),
            ("", "/team/", None, None, 390),
            ("edda", "/", "[data-view=timeline]", "timeline_opened", 390),
            ("edda", "/models/claude-3-5-sonnet/", None, None, 1440),
            ("bifrost", "/", "#view-results", "results_clicked", 1440),
            ("bifrost", "/harnesses/", None, None, 390),
            ("bifrost", "/tools/paseo/", None, None, 390),
            ("kvasir", "/", "#tab-budget", "tab_budget", 390),
            ("kvasir", "/method/", None, None, 1440),
        ]:
            try:
                check(browser, out / test[1].strip("/"), *test)
            except Exception as error:
                failed.append(test[:2])
                print("FAIL", test, traceback.format_exc()[-1200:], flush=True)
        check_boundaries(browser)
        browser.close()
    assert not failed, failed


if __name__ == "__main__":
    run(Path(sys.argv[1]))
