#!/usr/bin/env python3
"""Mirror the static landing page into publish/ for Lab /dev/landing-page/ preview.

GitHub Pages serves the repository root directly, while Lab serves <project>/publish/
at https://lab.prawdzik.eu/dev/landing-page/. Keeping index.html paths relative means
both origins work identically, and this script mirrors the files cleanly into publish/
(which is gitignored).
"""

from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "publish"


def main() -> None:
    if PUB.exists():
        shutil.rmtree(PUB)
    PUB.mkdir(parents=True)

    shutil.copy2(ROOT / "index.html", PUB / "index.html")
    shutil.copytree(ROOT / "assets", PUB / "assets")

    for subdir in ("workshop", "team"):
        src_dir = ROOT / subdir
        if src_dir.exists():
            shutil.copytree(src_dir, PUB / subdir)

    for app in ("ulam", "dock"):
        src = ROOT / app / "privacy" / "index.html"
        if not src.exists():
            continue
        dst = PUB / app / "privacy" / "index.html"
        dst.parent.mkdir(parents=True, exist_ok=True)
        html = src.read_text(encoding="utf-8")
        # Rewrite root-relative links only inside the gitignored preview copy so
        # /dev/landing-page/ulam/privacy/ loads assets cleanly under the /dev/ prefix.
        html = html.replace('href="/assets/', 'href="../../assets/')
        html = html.replace('src="/assets/', 'src="../../assets/')
        html = html.replace('href="/"', 'href="../../"')
        dst.write_text(html, encoding="utf-8")

    print(f"OK  mirrored preview into {PUB} -> https://lab.prawdzik.eu/dev/landing-page/")


if __name__ == "__main__":
    main()
