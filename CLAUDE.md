# CLAUDE.md — landing-page

The public front door of `blinkneuron.eu`: one page that shows what Krzysztof Prawdzik
builds after hours, plus the privacy policies the app stores need. Plain HTML, CSS and local
JavaScript. Optional product counts go to Kvasir after explicit opt-in on this site.
Keep the privacy policies free of measurement code. See docs/search-visibility.md.
GitHub Pages serves it from the repository root. The page carries English copy, and every
string has its Polish twin in a `data-pl` attribute beside it, so **the UI is English and
Polish while the code, the comments and this file stay English**
([`../xreal/CONSTITUTION.md`](../xreal/CONSTITUTION.md) §1). **English is the default** — an
owner decision of 2026-08-26: most of the audience for this page does not read Polish, and
the Polish reader is one click away. Conversation with the owner stays Polish.

The brand rules — the wordmark, the palette, the two type voices — belong to
[`../xreal/brand-blinkneuron.md`](../xreal/brand-blinkneuron.md). Do not restate them here
and do not invent a new colour on this page, except the documented Gallup CliftonStrengths
4-domain color exception scoped strictly to `.strengths-section`.

## The one invariant that must never break

**`https://blinkneuron.eu/ulam/privacy/` must answer, publicly, forever.**

The Google Play listing for Ulam points at that URL. A store listing whose privacy policy
404s is a policy violation, and the app can be pulled for it. Two things follow, and both
are load-bearing:

- The site is hosted **off the home lab**. The lab sleeps, loses its forwarded ports and
  gets restarted. A Play reviewer must never meet that.
- `python3 tools/check.py` asserts the file is there, that every internal link resolves and
  that `CNAME` still names the domain. Run it before every deploy. Keep it green.

## Domain notes

- **English is the page, Polish is the attribute.** `data-pl` holds the Polish HTML for a
  node. `assets/app.js` captures the English into `data-en` at load, so the page still reads
  with JavaScript switched off. A new text node needs both, or the PL switch shows a hole.
- **The address is never a `mailto:`.** The footer prints `krzysztof [at] blinkneuron.eu` and
  the copy button assembles the real address in JavaScript. That is deliberate anti-harvest
  work, and it applies to the privacy policies too. Do not "fix" it into a link.
- **Two controls, both hidden without JavaScript.** The language pair and the theme button
  live in `.controls[hidden]`, which `app.js` reveals. A control that cannot work must not be
  on the page. The theme has three states: stored light, stored dark, and no choice at all —
  the last one follows the system, so the dark tokens are written twice on purpose.
- **The status dots are semantic, not decoration.** Cyan means it runs and a visitor can
  open it. Violet means there is a gap — still being built. An empty ring means private.
  This is the brand's cyan/violet convention, so do not repaint a dot to taste.
- **Never publish a link to a private host.** `minerals`, `harpa` and `dadquest` hold family
  data and are meant to be reachable from the LAN and the tailnet only. They get a card and
  no link. Check what a host really answers to the open internet before you link it.
- **E2E visual & UX check habit (owner preference, 2026-12-07):** After non-trivial UI or layout
  changes, delegate a real-user end-to-end review to **Codex `gpt-6.2-sol` (high)** running on
  `X1-255` (via Playwright / `tools/x1-run`), walking through light/dark switches, EN/PL toggles,
  carousel, pipeline tabs, project filters, `<details>` drawers, scrolling, and layout shift checks
  on both desktop and mobile viewports.
- **Visual baseline for bespoke artwork (owner decision, 2026-12-04):** Prefer full-bleed,
  edge-to-edge architectural macro textures with purposeful abstraction and clean color-coded light
  channels — in the tactile Bifrost / Tron hardware style of `assets/img/team-systems-{dark,light}.webp`
  (Brokkr `va8vihb3svpv` / `85v5i43f2u8b`). Avoid isolated centered objects, mandalas, or floating
  spheres on empty backgrounds. Always ship a pixel-aligned light/dark twin pair.
- **A claim on this page carries its source.** "1038 tasks" comes from the Ulam corpus,
  "57 tests" from its suite. If a number cannot be traced to a repository, it does not go up.
- **The privacy policy text is owned by the app.** The wording came from
  `../ignacy-alfik/store/privacy.html`. A change to the policy is a change in both places.

## Behavioural guidelines (Andrej Karpathy skills)

1. **Think before coding** — state assumptions; ask when a significant call is ambiguous.
2. **Simplicity first** — the minimum that solves the problem. This page has no build step
   on purpose; adding one needs a reason bigger than taste.
3. **Surgical changes** — touch only what the task needs; match the surrounding style.
4. **Goal-driven execution** — verify end to end before calling it done.

## Repo commands

```bash
python3 -m http.server 8799        # http://127.0.0.1:8799
python3 tools/build_preview.py     # mirror into publish/ -> https://lab.prawdzik.eu/dev/landing-page/
python3 tools/check.py             # links, CNAME, privacy policy
python3 tools/check_siblings.py    # sibling bar matches xreal/brand-blinkneuron.md
tools/x1-run all                   # check, siblings, JS syntax, and Playwright screen checks on X1-255
/home/morph/projects/overworked/.venv/bin/python tools/og.py   # re-render assets/og.png
```

Deploy is a push to `main`. GitHub Pages publishes the repository root. The DNS records and
the first-time setup are in [`docs/deploy.md`](docs/deploy.md).

## Architecture in one breath

`index.html` (Overview), `workshop/index.html` (AI Pipeline & 16-project directory), and
`team/index.html` (Krzysztof & Anna Jaglińska-Prawdzik · Gallup × AI synergy) form the static
multi-page site with all Polish copy in `data-pl`/`data-pl-label` attributes; there is no build
step, so GitHub Pages serves the repository root directly while `tools/build_preview.py` mirrors
the site into gitignored `publish/` for `https://lab.prawdzik.eu/dev/landing-page/`.
`assets/style.css` holds every token in `:root` (wide `1480px` container, always-visible mobile
and desktop `.site-nav`, `<meta name="color-scheme">` synced dark/light faces, cross-document
`@view-transition`, scoped CliftonStrengths 4-domain tokens inside `.strengths-section`, and
shared `.doc` styles for the privacy pages). `assets/app.js` runs cleanly across all five pages:
theme manager (`bn.theme` + theme-aware `.webp` artwork swap), EN/PL switch, multi-address
anti-harvest email copy (`krzysztof`, `anna`), interactive Ulam spiral canvas, accessible
scroll-snap showcase carousel, 5-stage AI pipeline explorer, filterable workshop directory, and
team person + Gallup 4-domain filter. `ulam/privacy/` and `dock/privacy/` host the Google Play
privacy policies. `tools/check.py` guards links and policies, `tools/check_siblings.py` guards
the BlinkNeuron sibling bar, `tools/x1-run` + `tools/check_screens.py` verify all pages and
interactions on X1-255, `tools/og.py` redraws the social card from `tools/og.html`, and
`tools/shots.py` re-cuts the Ulam phone screenshots.

## Backlog (parked)

- **Site vision and purpose alignment with Anna (next priority):** Before touching cover visuals or
  copy again, define the exact purpose, audience, and positioning of `blinkneuron.eu` together with
  Anna (plus Anna's own rewritten bio and optional future 3rd specialist slot on `/team/`).
- **Parked artwork explorations (2026-12-09):** Keep live production on `v4` (`26f72fe`) as-is.
  Fresh art candidates stay parked for reuse after the vision is locked:
  - *Adaptive Exploration Topography* (Antigravity subscription, `publish/preview-art/01-topography.jpg`)
  - *Parametric Optical Wave* (Antigravity subscription, `publish/preview-art/02-optical-wave.jpg`)
  - *Adaptive AI Hardware* (Brokkr `gemini-nano-banana-3`, asset `u3bbjk22nbsx`, `publish/preview-art/03-nb3-hardware.jpg`)
- **Social card refresh:** Re-render `assets/og.png` via `tools/og.py` once the new vision and copy
  settle.
