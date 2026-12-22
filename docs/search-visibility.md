# Search visibility for BlinkNeuron

## Release on 2026-12-14

All four sites publish a robots.txt file and a sitemap. The main site uses static HTML.
The three tools link to their public reference material before the browser runs JavaScript.
Visitors can read these pages without a consent dialog. The optional local module starts measurement only after opt-in.

## Product measurement from 2026-12-14

- Each origin stores its own yes or no preference in local storage for 180 days.
  The inline control can change it at any time. No response means no sharing.
- Count each feature once per participating page load. Count focused time at 15, 60 and 180
  seconds. The clock starts when sharing starts. No content, identifiers or refusal events.
- Use only fixed event labels. The landing sends bodyless POST requests to the Kvasir counter
  with credentials omitted and the referrer limited to the origin. Keep the release in
  assets/usage.js and the SWAG allowlist in Kvasir in sync. The three tools use their own origins.
- The release label identifies a measurement cohort. Change it with the server allowlist
  before comparing a redesign. Daily product aggregates expire after 365 days.
- Keep usage.js and usage.css in sync with the three tools when the consent behavior changes.
  The site constants and action selectors differ. Run the live browser checks after deployment.
- Keep all three Google Play privacy pages outside the measurement scope.

| Site | Sitemap entries at release | Public example |
|---|---:|---|
| [BlinkNeuron](https://blinkneuron.eu/sitemap.xml) | 6 | [Engineering workshop](https://blinkneuron.eu/workshop/) |
| [Edda](https://edda.blinkneuron.eu/sitemap.xml) | 96 | [Claude 3.5 Sonnet dossier](https://edda.blinkneuron.eu/models/claude-3-5-sonnet/) |
| [Bifrost](https://bifrost.blinkneuron.eu/sitemap.xml) | 21 | [Paseo guide](https://bifrost.blinkneuron.eu/tools/paseo/) |
| [Kvasir](https://kvasir.blinkneuron.eu/sitemap.xml) | 2 | [Model selection method](https://kvasir.blinkneuron.eu/method/) |

The release check fetched all 125 entries and checked their canonical URLs. All three privacy policies returned HTTP 200.
Google Search Console verified four HTTPS URL prefixes. Keep the public Google verification files in each deployment.
The sitemap submission receipt confirms submission only. Check retrieval and indexing separately.

## Release checks

1. Run `python3 tools/check.py` before each landing page deployment. Keep the privacy pages and the domain intact.
2. Generate tool and model links from the same records as the interactive views. Preserve source dates and limitations.
3. Check each published sitemap and its links after deployment. Exclude arbitrary filter combinations and private hosts.
4. Keep repository topics and homepage links current. Give each technical guide a stable URL.

## Measurement

- Use [Google Search Console](https://search.google.com/search-console) for indexing, queries, clicks and AI visibility.
- Use [Bing Webmaster Tools](https://www.bing.com/webmasters/) for search traffic and AI citations.
- Count document requests by day and fixed categories on the three tools. Exclude identified probes and report named crawlers separately.
  The counters do not record IP addresses, raw user agents, URLs, query strings or raw referrers.
- Keep the data private. GitHub Traffic measures repositories. Automated jobs can clone a repository.
- The counters put requests from the home network and the Lab agents in the `own` category since
  22 December 2026. The proxy compares the address and never stores it. Earlier days mix our own
  requests with visitors. A phone on mobile data still counts as a visitor.
- Compare 23 December 2026 through 19 January 2027 with 20 January through 16 February 2027.
  Record when each page enters the index. Separate branded searches from specific engineering questions.
  Track relevant inquiries separately. A citation, a click and an inquiry measure different outcomes.

## References

- [Google on JavaScript rendering](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics) and [AI search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)
- [OpenAI search and training crawler controls](https://developers.openai.com/api/docs/bots)
- [Google AI performance](https://developers.google.com/search/blog/2026/12/search-generative-ai-insights) and [Bing citations](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/)
- [GitHub Traffic](https://docs.github.com/en/repositories/viewing-activity-and-data-for-your-repository/viewing-traffic-to-a-repository)

## Live consent checks

Run `uv run --with playwright playwright install chromium` once on the test host.
Run `uv run --with playwright python3 tools/check_usage.py /tmp/bn-usage-check`
against the deployed sites. The test marks its requests with the bn-probe user agent.
It saves screenshots outside the repository. Check the probe category in the [private
report](https://lab.prawdzik.eu/dev/homelab/visibility/) after its next refresh. Do not mix these events with visitor statistics.
