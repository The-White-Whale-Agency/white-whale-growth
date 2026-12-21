# twwa-growth

**A Claude Code plugin that gets a website found and turns visitors into customers.** For any business: local, online shop, software, content site. Existing sites and new ones.

[Русская версия](README.ru.md)

## Use it

```
/plugin marketplace add The-White-Whale-Agency/twwa-growth
/plugin install twwa-growth@twwa
```

Open your website's folder (or any folder, if you only have the address) and type:

```
/twwa-growth
```

That is all you need to remember. The first time it audits everything. After that it tells you where you stand and what to do next.

## The eight commands

You can call each directly. You do not have to.

| Command | In one sentence |
|---|---|
| `/twwa-growth` | Start here: picks the right step for you |
| `/twwa-audit` | Checks everything and says what to do first |
| `/twwa-fix` | Makes a change safely: separate branch, tests, your yes, live check, undo |
| `/twwa-content` | Plans and writes pages and articles from your own facts |
| `/twwa-backlinks` | Finds sites that should mention you and writes to them, only with your permission |
| `/twwa-local` | Google Maps: business profile and reviews |
| `/twwa-ai` | Whether ChatGPT, Gemini and Google's AI answers name you |
| `/twwa-progress` | Did it work: numbers, enquiries, reports |

```mermaid
flowchart LR
  A[audit] --> B[fix / content / backlinks / local / ai]
  B --> C[progress]
  C --> A
```

## What the audit does

Asking an assistant "what should I improve?" gets an opinion about what it happened to look at. The audit is a procedure:

1. **Measures.** Reads every source file, crawls up to 500 pages, measures speed, and reads your Search Console and Analytics data if a connector is available or you import an export.
2. **Tests.** Runs your project's own build and tests.
3. **Looks from four sides.** Separate reviewers for the code, the visitor's view on phone and desktop, the content, and the market (who ranks above you and why).
4. **Doubts itself.** A skeptic tries to disprove every claim. What cannot be confirmed is shown separately and does not count.
5. **Scores and decides.** Eight areas, each with arithmetic you can follow, five actions, a content plan, and a plain list of what was **not** checked. As `report.html` and `report.md`. The next audit shows what changed.

## What it will not do

- Publish, merge or send anything you have not seen and approved.
- Promise a ranking, or invent a number, a price or a review.
- Buy or swap links, reward reviews, mass-produce pages, run bots. These get sites penalised.
- Send cold e-mail to Germany, Austria or Switzerland. Elsewhere only after you have checked your target country's rules. It is not legal advice.

Your files stay on your computer. See [PRIVACY.md](PRIVACY.md).

## What is built in, and what is not

| Works | Not yet |
|---|---|
| Any site by address; deeper with the source code | One-click publishing into WordPress, Shopify and other CMS (it uses a connected tool or hands you finished files) |
| Audit labels in English, German, Russian | Built-in legal checks beyond Germany and Austria (elsewhere: "not checked") |
| Outreach through your own mail tool, one message at a time | A backlink index of its own (it checks pages it finds by web search) |
| Google Search Console, GA4 (through connectors or exports), Bing, Business Profile | Writing prompts for AI-visibility runs in languages other than German is done by hand |

The deepest checks are for local businesses in Germany, where the plugin started.

## Data setup (all optional)

Without any of these everything runs; what could not be measured is reported as not checked.

| Source | What it adds | Setup |
|---|---|---|
| Google Search Console and GA4 | your real searches, visitors, enquiries | no login of ours: a connector in your Claude session (asked before use) or an export from Search Console: [`references/google-access.md`](references/google-access.md) |
| Bing Webmaster Tools | Bing searches, index, links | API key |
| Google Business Profile | profile data, reviews, prepared edits you paste | [`skills/twwa-local/references/gbp-api-setup.md`](skills/twwa-local/references/gbp-api-setup.md) |
| PageSpeed Insights | speed values | optional API key |
| Paid data providers | localised results, volumes, backlinks | `data/providers.json`; off until you set a spend cap |

Requirements: Claude Code, Python 3.9 or newer, git. No Python packages.

## Inside

```
skills/      the 8 commands
agents/      4 audit reviewers, 1 skeptic, 1 writer, 1 editor
scripts/     the measuring and guarding tools (Python standard library only)
templates/   state folder, ready-made site pieces, schedules
references/  shared rules
tests/       unit tests and a fixture site, no network
```

Your project gets a folder `.twwa-growth/` with business facts, the action log, approvals and score history. `out/` inside it (reports, e-mail drafts, addresses) is kept out of git.

## Status

Version 0.4.0. Scripts are covered by 180 unit tests (no network). The knowledge base is checked against Google's documents once a month ([`docs/monthly-review.md`](docs/monthly-review.md)). The instructions the model follows have been checked for broken commands but not yet proven on many real projects: treat the first results with care and report what goes wrong. Provider adapters and the Business Profile connector are built from vendor documentation and not all verified with a live call. See [`CHANGELOG.md`](CHANGELOG.md) and [`DECISIONS.md`](DECISIONS.md).

## Credits

The link-building tactics in `/twwa-backlinks` draw on the `link-building` skill in Corey Haines' [marketingskills](https://github.com/coreyhaines31/marketingskills) (MIT). Other checks restate ideas from [claude-seo](https://github.com/AgriciDaniel/claude-seo) (MIT), the `seo-growth` skill by AI Builder Club (MIT), [marketing-skills](https://github.com/kostja94/marketing-skills) (MIT), `unslop` (CC BY 4.0) and `unlazy` (MIT). None copied. The research behind the thresholds is listed with dates in [`docs/research/sources.md`](docs/research/sources.md).

## Third-party services

- **Google data** comes from connectors you add to Claude yourself (for example Google's official [Analytics MCP](https://github.com/googleanalytics/google-analytics-mcp)) or from files you export. The plugin has no Google sign-in; no secret, token or key ships with it.
- **Client data.** If you work for others, access they grant you and any processing agreement are your responsibility.
- Google, Google Analytics, Search Console and Google Business Profile are trademarks of Google LLC. This project is not affiliated with or endorsed by Google.

## License

MIT. See [`LICENSE`](LICENSE). Made by [The White Whale Agency](https://github.com/The-White-Whale-Agency).
