#!/usr/bin/env python3
"""Mirror the current landing page plus tagged historical versions into publish/.

GitHub Pages serves the repository root directly, while Lab serves <project>/publish/
at https://lab.prawdzik.eu/dev/landing-page/. This script mirrors the current working
tree into publish/ AND extracts git-tagged snapshots (v1, v2, ...) into
publish/versions/<tag>/ alongside a comparison index at /dev/landing-page/versions/
so Krzysztof and Anna can compare versions side by side on a phone.
"""

from pathlib import Path
import shutil
import subprocess
import tarfile
import io

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "publish"

ARCHIVED_TAGS = [
    (
        "v1",
        "V1 — Oryginał storytellingowy",
        "V1 — Original storytelling single page",
        "Jednostronicowa wersja sprzed przebudowy: prosty, szczery ton „Edukację dostałem za darmo”, Ulam, 6 kart projektów i Top 5 Gallupa bez kolorów domen.",
        "Single-page original before the redesign: disarmingly honest voice, Ulam feature, 6 project cards, and monochrome Top 5 Gallup.",
    ),
    (
        "v2",
        "V2 — Pierwszy redesign (3 strony, produkcja z 3.12)",
        "V2 — First 3-page redesign (deployed 2026-12-03)",
        "Podział na Start / Warsztat / Zespół, nowe grafiki WebP, Homelab i profil Anny — w tonie bliższym ofercie doradczej AI (wersja po pierwszych uwagach Ani o zbyt generycznej „okładce”).",
        "Split into Overview / Workshop / Team with new WebP art, Homelab, and Anna's profile — written in a heavier AI-consultancy tone.",
    ),
]


def rewrite_root_links(html: str, depth: int) -> str:
    prefix = "../" * depth
    html = html.replace('href="/assets/', f'href="{prefix}assets/')
    html = html.replace('src="/assets/', f'src="{prefix}assets/')
    html = html.replace('data-art-light="/assets/', f'data-art-light="{prefix}assets/')
    html = html.replace('data-art-dark="/assets/', f'data-art-dark="{prefix}assets/')
    html = html.replace('href="/ulam/privacy/"', f'href="{prefix}ulam/privacy/"')
    html = html.replace('href="/dock/privacy/"', f'href="{prefix}dock/privacy/"')
    html = html.replace('href="/harpa/privacy/"', f'href="{prefix}harpa/privacy/"')
    html = html.replace('href="/"', f'href="{prefix or "./"}"')
    return html


def export_tag(tag: str, dest: Path) -> bool:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "archive", "--format=tar", tag],
        capture_output=True,
    )
    if proc.returncode != 0:
        return False
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode="r:") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            rel = Path(member.name)
            # Only copy web-facing files into the preview archive.
            if rel.parts[0] in ("tools", "docs") or rel.name.startswith(".") or rel.name in ("CLAUDE.md", "README.md", "CNAME", "robots.txt", "sitemap.xml", "404.html"):
                continue
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            data = tf.extractfile(member).read()
            if rel.suffix == ".html":
                depth = len(rel.parts) - 1
                text = rewrite_root_links(data.decode("utf-8"), depth)
                target.write_text(text, encoding="utf-8")
            else:
                target.write_bytes(data)
    return True


def write_versions_hub(exported: list[tuple[str, str, str, str, str]]) -> None:
    cards = [
        """      <article class="card">
        <p class="status live mono"><i class="dot"></i><span>Aktualna wersja robocza (V3)</span></p>
        <h3>V3 — Szczery storytelling + 3 podstrony</h3>
        <p>Przywrócony szczery, ludzki ton z V1 („Edukację dostałem za darmo”, „Dobry silnik, kiepska kierownica”) w układzie 3 lekkich podstron, z grafikami WebP, Homelabem i podstroną Zespół skupioną na realnym dopełnieniu bez agencyjnych frazesów.</p>
        <p class="card-link"><a href="../">Otwórz V3 (Start) →</a> · <a href="../team/">Zespół V3 →</a></p>
      </article>"""
    ]

    for tag, title_pl, _title_en, desc_pl, _desc_en in exported:
        extra_team = f' · <a href="{tag}/team/">Zespół {tag.upper()} →</a>' if (PUB / "versions" / tag / "team" / "index.html").exists() else ""
        cards.append(
            f"""      <article class="card">
        <p class="status private mono"><i class="dot"></i><span>Archiwum · tag git {tag}</span></p>
        <h3>{title_pl}</h3>
        <p>{desc_pl}</p>
        <p class="card-link"><a href="{tag}/">Otwórz {tag.upper()} →</a>{extra_team}</p>
      </article>"""
        )

    hub_html = f"""<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<script>try{{var t=localStorage.getItem('bn.theme');if(t==='dark'||t==='light'){{document.documentElement.dataset.theme=t;var m=document.querySelector('meta[name="color-scheme"]');if(m)m.content=t;}}}}catch(e){{}}</script>
<title>BlinkNeuron — archiwum wersji (V1 / V2 / V3)</title>
<link rel="stylesheet" href="../assets/style.css?v=20261203f">
</head>
<body>
<header class="site-head">
  <div class="wrap head-row">
    <div class="brand-cluster">
      <a class="wordmark" href="../"><span>blink</span><b>neuron</b></a>
      <p class="byline mono">Lab preview · Porównanie wersji V1 / V2 / V3</p>
    </div>
    <nav class="site-nav" aria-label="Versions">
      <a href="../">V3 (Nowa)</a>
      <a href="v2/">V2</a>
      <a href="v1/">V1</a>
    </nav>
    <div class="controls" hidden>
      <button type="button" class="theme-btn" id="theme" aria-label="Switch theme">
        <svg class="i-moon" viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><path fill="currentColor" d="M20.7 14.2A8.6 8.6 0 0 1 9.8 3.3a.8.8 0 0 0-1.1-.9 9.9 9.9 0 1 0 12.9 12.9.8.8 0 0 0-.9-1.1Z"/></svg>
        <svg class="i-sun" viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="currentColor"/><g stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M12 2.6v2.2M12 19.2v2.2M2.6 12h2.2M19.2 12h2.2M5.4 5.4l1.6 1.6M17 17l1.6 1.6M18.6 5.4 17 7M7 17l-1.6 1.6"/></g></svg>
      </button>
    </div>
  </div>
</header>
<main class="wrap">
  <section class="sub-hero">
    <div>
      <p class="eyebrow">Archiwum podglądu · wyłącznie na /dev/</p>
      <h1>Porównanie wersji BlinkNeuron (V1, V2, V3)</h1>
      <p class="lede">Każda wersja jest otagowana w gicie (<code>v1</code>, <code>v2</code>) i dostępna tutaj na żywo obok aktualnej wersji roboczej <b>V3</b>, żeby łatwo porównać ton, okładkę i strukturę na telefonie.</p>
    </div>
  </section>
  <section>
    <div class="cards">
{chr(10).join(cards)}
    </div>
  </section>
</main>
<script src="../assets/app.js?v=20261203f" defer></script>
</body>
</html>
"""
    (PUB / "versions").mkdir(parents=True, exist_ok=True)
    (PUB / "versions" / "index.html").write_text(hub_html, encoding="utf-8")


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

    for app in ("ulam", "dock", "harpa"):
        src = ROOT / app / "privacy" / "index.html"
        if not src.exists():
            continue
        dst = PUB / app / "privacy" / "index.html"
        dst.parent.mkdir(parents=True, exist_ok=True)
        html = rewrite_root_links(src.read_text(encoding="utf-8"), 2)
        dst.write_text(html, encoding="utf-8")

    exported = []
    for entry in ARCHIVED_TAGS:
        if export_tag(entry[0], PUB / "versions" / entry[0]):
            exported.append(entry)
    write_versions_hub(exported)

    print(f"OK  mirrored V3 + {[e[0] for e in exported]} into {PUB} -> https://lab.prawdzik.eu/dev/landing-page/versions/")


if __name__ == "__main__":
    main()
