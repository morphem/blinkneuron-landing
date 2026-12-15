"""Audit BlinkNeuron header parity, theme persistence, overflow and sibling links."""
from pathlib import Path
import sys
from urllib.parse import urlsplit
import json

from playwright.sync_api import sync_playwright

UA = "Mozilla/5.0 (compatible; bn-probe/1.0)"
SITES = [
    ("landing", "blinkneuron.eu", "https://blinkneuron.eu/"),
    ("kvasir", "kvasir.blinkneuron.eu", "https://kvasir.blinkneuron.eu/"),
    ("bifrost", "bifrost.blinkneuron.eu", "https://bifrost.blinkneuron.eu/"),
    ("edda", "edda.blinkneuron.eu", "https://edda.blinkneuron.eu/"),
]
SNAP = """() => {
  const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
    return {x: r.x, y: r.y, w: r.width, h: r.height}; };
  const visible = s => [...document.querySelectorAll(s)].filter(e => {
    const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && c.display !== 'none'
      && c.visibility !== 'hidden' && Number(c.opacity) !== 0;
  }).length;
  return {
    effective: document.querySelector("#theme").dataset.effective,
    theme: box(document.querySelector('#theme')),
    links: [...document.querySelectorAll('.siblings a')].map(a => ({
      href: a.href, host: new URL(a.href).hostname,
      current: a.getAttribute('aria-current') || '',
      weight: getComputedStyle(a).fontWeight, rect: box(a)
    })),
    sun: visible('#theme svg.i-sun, #theme svg.theme-sun'),
    moon: visible('#theme svg.i-moon, #theme svg.theme-moon'),
    overflow: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth) - document.documentElement.clientWidth,
    stored: localStorage.getItem('bn.theme') || '',
    htmlTheme: document.documentElement.dataset.theme || ''
  };
}"""

SCHEMES = ("light", "dark")


def assess(page, scheme, host, baseline):
    page.locator("#theme").wait_for(state="visible")
    page.evaluate("document.fonts.ready.then(() => true)")
    snap = page.evaluate(SNAP)
    links = snap["links"]
    assert [a["host"] for a in links] == [site[1] for site in SITES], links
    assert [a["host"] for a in links if a["current"] == "page"] == [host], links
    assert next(a["weight"] for a in links if a["host"] == host) == "700"
    assert snap["overflow"] <= 0, snap
    assert snap["effective"] == scheme, snap
    assert (snap["sun"], snap["moon"]) == ((1, 0) if scheme == "dark" else (0, 1)), snap
    assert scheme != snap["stored"] or snap["htmlTheme"] == scheme
    geometry = [a["rect"] for a in links] + [snap["theme"]]
    if baseline:
        for old, new in zip(baseline, geometry):
            assert all(abs(old[k] - new[k]) < 0.1 for k in old), (host, old, new)
    assert links[-1]["rect"]["x"] + links[-1]["rect"]["w"] <= snap["theme"]["x"]
    return geometry


def check_cycle(browser, out, width, scheme, report):
    context = browser.new_context(
        viewport={"width": width, "height": 900}, color_scheme=scheme,
        reduced_motion="reduce", user_agent=UA, locale="en-US",
    )
    requests = []
    context.on("request", lambda r: requests.append(r.url) if "/_usage" in r.url else None)
    try:
        page = context.new_page()
        page.set_default_timeout(10000)
        page.goto(SITES[0][2])
        baseline = None
        for i, (name, host, _) in enumerate(SITES):
            assert urlsplit(page.url).hostname == host, page.url
            page.evaluate("window.scrollTo(0, 0)")
            baseline = assess(page, scheme, host, baseline)
            report.append(dict(site=name, width=width, scheme=scheme, boxes=baseline))
            page.screenshot(path=out / f"{name}-{width}-{scheme}.png",
                            clip=dict(x=0, y=0, width=width, height=180))
            target = "light" if scheme == "dark" else "dark"
            button = page.locator("#theme")
            button.click()
            assess(page, target, host, baseline)
            page.reload()
            assess(page, target, host, baseline)
            assert page.evaluate("localStorage.getItem('bn.theme')") == target
            button.click()
            assess(page, scheme, host, baseline)
            assert page.evaluate("localStorage.getItem('bn.theme')") is None
            _, next_host, _ = SITES[(i + 1) % len(SITES)]
            page.locator(".siblings a").nth((i + 1) % len(SITES)).click()
            page.wait_for_url(lambda u: urlsplit(u).hostname == next_host)
            print(f"{width} {scheme} {name} -> {next_host} OK", flush=True)
        assess(page, scheme, SITES[0][1], baseline)
        assert not requests, requests
    finally:
        context.close()


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    report, failures = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for width in (390, 1440):
            for scheme in SCHEMES:
                try:
                    check_cycle(browser, out, width, scheme, report)
                except Exception as error:
                    failures.append((width, scheme, repr(error)))
        browser.close()
    (out / "measurements.json").write_text(json.dumps(report, indent=2))
    assert not failures, failures


if __name__ == "__main__":
    run(Path(sys.argv[1]))
