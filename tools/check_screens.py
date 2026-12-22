#!/usr/bin/env python3
"""Browser verification and screenshot capture for blinkneuron.eu.

Run on X1-255 through `tools/x1-run screens`:

    uv run --with playwright python3 tools/check_screens.py [output-dir]

Verifies all three main pages (/, /workshop/, /team/) plus the three Google Play
privacy pages (/ulam/privacy/, /dock/privacy/, /harpa/privacy/) across desktop and 390px phone viewports in
light/dark and EN/PL modes, plus interactive assertions.
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def start_server() -> tuple[ThreadingHTTPServer, str]:
    handler = partial(_QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def check_view(
    browser,
    origin: str,
    out_dir: Path,
    *,
    name: str,
    path: str,
    width: int,
    height: int,
    theme: str,
    lang: str,
) -> list[str]:
    errors: list[str] = []
    context = browser.new_context(viewport={"width": width, "height": height})
    context.add_init_script(
        f"localStorage.setItem('bn.theme', {theme!r}); localStorage.setItem('bn.lang', {lang!r});"
    )
    page = context.new_page()
    page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
    page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
    page.on(
        "response",
        lambda resp: errors.append(f"HTTP {resp.status}: {resp.url}") if resp.status >= 400 else None,
    )

    page.goto(origin + path, wait_until="networkidle")
    page.wait_for_timeout(280)

    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    if overflow > 0:
        errors.append(f"horizontal overflow by {overflow}px")

    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    page.wait_for_timeout(200)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(150)

    # Slides outside the carousel viewport load lazily. Load every image before the check.
    page.evaluate(
        """() => Promise.race([
            Promise.all(Array.from(document.images, (img) => {
                img.loading = 'eager';
                return img.decode().catch(() => {});
            })),
            new Promise((done) => setTimeout(done, 8000)),
        ])"""
    )
    broken = page.evaluate(
        """() => Array.from(document.querySelectorAll('img'))
            .filter(img => img.naturalWidth === 0)
            .map(img => img.getAttribute('src'))"""
    )
    if broken:
        errors.append(f"broken images: {broken}")

    shot = out_dir / f"{name}.png"
    page.screenshot(path=str(shot), full_page=True)
    status = "FAIL" if errors else "ok  "
    print(f"{status} {name} ({width}x{height} {theme} {lang}) -> {shot}")
    context.close()
    return [f"{name}: {e}" for e in errors]


def check_interactions(browser, origin: str, out_dir: Path) -> list[str]:
    failures: list[str] = []
    context = browser.new_context(viewport={"width": 1600, "height": 1000})
    context.add_init_script("localStorage.setItem('bn.theme', 'light'); localStorage.setItem('bn.lang', 'en');")
    page = context.new_page()
    page.on("pageerror", lambda exc: failures.append(f"interaction pageerror: {exc}"))

    # A. Home page: theme toggle, PL toggle, carousel 4 slides.
    page.goto(origin + "/", wait_until="networkidle")
    page.click("#theme")
    page.wait_for_timeout(150)
    art_src = page.get_attribute("img.theme-art", "src") or ""
    if "-dark.webp" not in art_src:
        failures.append(f"theme toggle did not swap artwork to dark variant (got {art_src!r})")

    page.click('button.lang-btn[data-lang="pl"]')
    page.wait_for_timeout(150)
    if page.get_attribute("html", "lang") != "pl":
        failures.append("PL language toggle failed on /")

    page.click('button[data-carousel-dir="next"]')
    page.wait_for_timeout(500)
    active_markers = page.evaluate(
        "Array.from(document.querySelectorAll('#carousel-markers button')).map(b => b.getAttribute('aria-current'))"
    )
    if active_markers != [None, "true", None, None]:
        failures.append(f"carousel next did not activate slide 2 (markers={active_markers!r})")

    # B. Workshop page: pipeline tab 4 + project filter 'stem'.
    page.goto(origin + "/workshop/", wait_until="networkidle")
    page.click("#pipe-tab-3")
    page.wait_for_timeout(150)
    pipe_title = (page.text_content("#pipe-title") or "").strip()
    if "X1-255" not in pipe_title:
        failures.append(f"pipeline tab 4 did not update panel (title={pipe_title!r})")

    page.click('button.filter-btn[data-filter="stem"]')
    page.wait_for_timeout(150)
    visible_cards = page.locator("#project-grid .card:not([hidden])").count()
    if visible_cards != 5:
        failures.append(f"project filter 'stem' expected 5 cards, got {visible_cards}")

    # C. Team page: expand Krzysztof's & Anna's individual Gallup Top 10 drawers cleanly.
    page.goto(origin + "/team/", wait_until="networkidle")
    page.click("#gallup-anna summary")
    page.wait_for_timeout(150)
    anna_items = page.locator("#gallup-anna .mini-talents li").count()
    if anna_items != 10:
        failures.append(f"Anna individual Gallup drawer expected 10 items, got {anna_items}")
    page.locator("#profiles").screenshot(path=str(out_dir / "team-profiles-anna-open-dark-pl.png"))

    context.close()
    print(f"{'FAIL' if failures else 'ok  '} interactive assertions")
    return failures


def main() -> None:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "screens"
    out_dir.mkdir(parents=True, exist_ok=True)

    server, origin = start_server()
    failures: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                views = [
                    ("home-desktop-light-en", "/", 1600, 1000, "light", "en"),
                    ("home-phone-dark-pl", "/", 390, 844, "dark", "pl"),
                    ("workshop-desktop-dark-pl", "/workshop/", 1600, 1000, "dark", "pl"),
                    ("workshop-phone-light-en", "/workshop/", 390, 844, "light", "en"),
                    ("team-desktop-light-pl", "/team/", 1600, 1000, "light", "pl"),
                    ("team-desktop-dark-en", "/team/", 1600, 1000, "dark", "en"),
                    ("team-phone-dark-pl", "/team/", 390, 844, "dark", "pl"),
                    ("ulam-privacy-light", "/ulam/privacy/", 1280, 900, "light", "pl"),
                    ("dock-privacy-dark", "/dock/privacy/", 1280, 900, "dark", "pl"),
                    ("harpa-privacy-light", "/harpa/privacy/", 390, 844, "light", "pl"),
                ]
                for name, path, w, h, theme, lang in views:
                    failures.extend(
                        check_view(
                            browser,
                            origin,
                            out_dir,
                            name=name,
                            path=path,
                            width=w,
                            height=h,
                            theme=theme,
                            lang=lang,
                        )
                    )
                failures.extend(check_interactions(browser, origin, out_dir))
            finally:
                browser.close()
    finally:
        server.shutdown()

    if failures:
        print("\n".join(failures), file=sys.stderr)
        sys.exit(1)
    print(f"All screen and interaction checks passed ({out_dir}).")


if __name__ == "__main__":
    main()
