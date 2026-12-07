#!/usr/bin/env python3
"""Check that index.html carries the BlinkNeuron sibling bar and matches xreal/brand-blinkneuron.md."""

from html.parser import HTMLParser
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
BRAND = ROOT.parent / "xreal" / "brand-blinkneuron.md"
CURRENT = "blinkneuron"

# (name, URL, title text), in the order of the brand table. The wordmark row comes first.
SIBLINGS = [
    ("blinkneuron", "https://blinkneuron.eu", "BlinkNeuron home"),
    ("Kvasir", "https://kvasir.blinkneuron.eu", "Which AI agent to start, from live benchmarks"),
    ("Bifrost", "https://bifrost.blinkneuron.eu", "AI agent control planes, compared"),
    ("Edda", "https://edda.blinkneuron.eu", "Official AI Model Cards and System Cards"),
]


class _Bar(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.navs = 0
        self.depth = 0
        self.links: list[dict[str, str]] = []
        self.link: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        if tag == "nav" and attr_map.get("aria-label") == "BlinkNeuron services":
            self.navs += 1
            self.depth = 1
            return
        if not self.depth:
            return
        if tag == "nav":
            self.depth += 1
        if tag == "a":
            self.link = {**attr_map, "text": ""}

    def handle_endtag(self, tag: str) -> None:
        if not self.depth:
            return
        if tag == "a" and self.link is not None:
            self.links.append(self.link)
            self.link = None
        if tag == "nav":
            self.depth -= 1

    def handle_data(self, data: str) -> None:
        if self.link is not None:
            self.link["text"] += data


def main() -> None:
    parser = _Bar()
    parser.feed((ROOT / "index.html").read_text(encoding="utf-8"))
    if parser.navs != 1:
        sys.exit(f"FAIL  expected 1 BlinkNeuron services nav in index.html, found {parser.navs}")

    found = [(a["text"].strip(), a.get("href"), a.get("title")) for a in parser.links]
    if found != SIBLINGS:
        sys.exit(f"FAIL  sibling bar links {found!r} != {SIBLINGS!r}")

    current = [a["text"].strip() for a in parser.links if a.get("aria-current") == "page"]
    if current != [CURRENT]:
        sys.exit(f"FAIL  expected aria-current='page' on {[CURRENT]!r}, found {current!r}")

    if BRAND.exists():
        text = BRAND.read_text(encoding="utf-8")
        section = text.split("## Sibling bar", 1)[1].split("\n## ", 1)[0]
        rows = re.findall(
            r"^\|\s*(—|\d+)\s*\|\s*([^|]+?)\s*\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|$",
            section,
            re.MULTILINE,
        )
        if not rows or rows[0][0] != "—" or [r[0] for r in rows[1:]] != [str(n) for n in range(1, len(rows))]:
            sys.exit("FAIL  could not parse Sibling bar table in xreal/brand-blinkneuron.md")
        table = [(re.sub(r"`|\s*\(wordmark\)", "", name), url, title) for _, name, url, title in rows]
        if table != SIBLINGS:
            sys.exit(f"FAIL  SIBLINGS {SIBLINGS!r} != brand table {table!r}")
        print("OK  sibling bar matches SIBLINGS and xreal/brand-blinkneuron.md")
    else:
        print("OK  sibling bar matches SIBLINGS (xreal not present)")


if __name__ == "__main__":
    main()
