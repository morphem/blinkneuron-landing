#!/usr/bin/env python3
"""Guard the one thing that must never break: every published link resolves.

The Google Play listings for Ulam, BlinkNeuron Varde and Harpa point at
https://blinkneuron.eu/ulam/privacy/, https://blinkneuron.eu/dock/privacy/ and
https://blinkneuron.eu/harpa/privacy/.
A store listing with a dead privacy-policy URL is a policy violation, so this
check runs before every deploy.

    python3 tools/check.py
"""
import json
import re
from xml.etree import ElementTree
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = "blinkneuron.eu"
PRIVACY = {
    "ulam": "eu.blinkneuron.ulam",
    "dock": "eu.blinkneuron.varde",
    "harpa": "eu.blinkneuron.harpa",
}

LINK = re.compile(r'(?:href|src)="([^"]+)"')
EXTERNAL = ("http://", "https://", "mailto:", "tel:", "data:", "#")

errors = []


def check_links() -> None:
    for page in sorted(ROOT.rglob("*.html")):
        if "tools" in page.relative_to(ROOT).parts:
            continue
        for target in LINK.findall(page.read_text(encoding="utf-8")):
            if target.startswith(EXTERNAL):
                continue
            path = target.split("#")[0].split("?")[0]
            if not path:
                continue
            resolved = ROOT / path.lstrip("/") if path.startswith("/") else page.parent / path
            if resolved.is_dir() or path.endswith("/"):
                resolved = resolved / "index.html"
            if not resolved.exists():
                errors.append(f"{page.relative_to(ROOT)} -> {target} is missing")
        # app.js swaps -light for -dark in a srcset, so both files must exist.
        for srcset in re.findall(r'srcset="([^"]+)"', page.read_text(encoding="utf-8")):
            for target in re.findall(r"(\S+) \d+w", srcset):
                for name in {target, target.replace("-light", "-dark")}:
                    if not (page.parent / name).exists():
                        errors.append(f"{page.relative_to(ROOT)} -> {name} is missing")


def check_domain() -> None:
    cname = ROOT / "CNAME"
    if not cname.exists():
        errors.append("CNAME is missing — GitHub Pages will drop the custom domain")
    elif cname.read_text().strip() != DOMAIN:
        errors.append(f"CNAME says {cname.read_text().strip()!r}, expected {DOMAIN!r}")


def check_privacy() -> None:
    for app, package in PRIVACY.items():
        page = ROOT / app / "privacy" / "index.html"
        if not page.exists():
            errors.append(f"{app}/privacy/index.html is missing — the Play listing points at it")
            continue
        text = page.read_text(encoding="utf-8")
        for needle in (package, "krzysztof"):
            if needle not in text:
                errors.append(f"the {app} privacy policy no longer names {needle}")


def check_search() -> None:
    base = f"https://{DOMAIN}/"
    if f"Sitemap: {base}sitemap.xml" not in (ROOT / "robots.txt").read_text():
        errors.append("robots.txt must link to the sitemap")
    urls = [node.text for node in ElementTree.parse(ROOT / "sitemap.xml").findall(".//{*}loc")]
    pages = ["", "workshop/", "team/"]
    expected = pages + [f"{app}/privacy/" for app in PRIVACY]
    if sorted(urls) != sorted(base + path for path in expected):
        errors.append("The sitemap must list each public page once")
    for path in expected:
        text = (ROOT / path / "index.html").read_text(encoding="utf-8")
        if f'<link rel="canonical" href="{base}{path}">' not in text:
            errors.append(f"{path} has an incorrect canonical URL")
        if path in pages:
            match = re.search(r'<script type="application/ld\+json">(.*?)</script>', text, re.S)
            if not match or json.loads(match[1]).get("url") != base + path:
                errors.append(f"{path} needs structured data with the canonical URL")


check_search()
check_links()
check_domain()
check_privacy()

if errors:
    for error in errors:
        print(f"FAIL  {error}")
    sys.exit(1)

print("OK  links resolve, CNAME is right, the privacy policy is in place")
