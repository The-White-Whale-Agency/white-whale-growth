# White Whale Growth

![How White Whale Growth works: your website is measured, four reviewers look at it, a skeptic tries to disprove them, you get a report and decide, the result is measured again](assets/how-it-works.gif)

**A plugin for AI coding assistants that gets a website found and turns visitors into customers.** It works in Claude Code, Codex and the ChatGPT desktop app, GitHub Copilot, Google Antigravity and Grok Build. For any kind of website: local, online shop, software, content site. Existing sites and new ones.

**Commercial use is not allowed** without our written permission: that includes a company checking its own website. Free to try and study for yourself. [What the licence allows](#license)

[Русская версия](README.ru.md)

## What stands behind it

Advice about search is everywhere, and much of it is outdated, guessed or written to sell something. Before writing the plugin we did the sorting, so that you do not have to and your assistant does not repeat myths with confidence.

**What we studied**

- A thorough analysis of information on the internet: Google's official documentation and that of other search and AI providers, independent tests and data studies, surveys of practitioners, and the legal rules for reviews and outreach.
- How agencies organise this work and what comparable services do well and badly.
- The documentation on Skills (the format AI assistants load instructions from) and many existing skills and plugins: what is worth keeping, what is useless, what would get a site penalised.

**How the decisions were made**

- Every rule in [the knowledge base](references/principles.md) says how strong its evidence is: an official document, a controlled test, an observation, an opinion, or our own decision. A decision is never dressed up as a fact.
- For Google Search, Google's documentation beats any outside study. Where the evidence conflicts or ends, we say so.
- What can be counted is counted by scripts, not guessed by the model.
- We ran the audit on our own website, found claims that were wrong, and fixed the causes.

**Why it keeps changing**

Google's documents and the Skill documentation are updated often, sometimes several times a month. So every rule carries a date, and once a month we check what changed and update the plugin. An audit is only as good as what it rests on.

## What it does for you

One command, one full audit, five things to do first. Then it helps you do them, only with your yes, and measures whether they worked.

## Install

Your assistant has to be able to run commands on your computer: a chat in the browser cannot. You also need Python 3.9 or newer and git. No Python packages.

### Claude Code

```
/plugin marketplace add The-White-Whale-Agency/white-whale-growth
/plugin install white-whale-growth@white-whale
```

### Codex and the ChatGPT desktop app

```
codex plugin marketplace add The-White-Whale-Agency/white-whale-growth
codex plugin add white-whale-growth@white-whale
```

Then start a new session (restart the ChatGPT app). No `codex` command on a Mac with the ChatGPT app? Use `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex` instead. Codex blocks network access for commands by default: allow it when asked, or nothing can be measured.

### GitHub Copilot CLI and VS Code

```
copilot plugin marketplace add The-White-Whale-Agency/white-whale-growth
copilot plugin install white-whale-growth@white-whale
```

In VS Code: Command Palette, **Chat: Install Plugin from Source**, then `https://github.com/The-White-Whale-Agency/white-whale-growth`.

### Google Antigravity

```
agy plugin install https://github.com/The-White-Whale-Agency/white-whale-growth
```

### Grok Build (formerly Cursor)

```
git clone https://github.com/The-White-Whale-Agency/white-whale-growth ~/.cursor/plugins/local/white-whale-growth
```

Restart, or run **Developer: Reload Window**, and check under **Customize**.

### Other tools

A tool that reads [Agent Plugins](https://agent-plugins.org/compatible-clients) can load the plugin from this repository; see its own instructions. Copying single skill folders does not work, because the seven skills share the scripts at the root.

| Where | What we tried ourselves |
|---|---|
| Claude Code | installed and in use |
| Codex | version 0.5.0 installed, its skills appeared, a script ran from a skill's instructions; no full audit yet |
| Copilot, VS Code, Antigravity, Grok Build | nothing yet: the steps above come from their documentation. Tell us what breaks |

## Use it

Open your website's folder (or any folder, if you only have the address). In Claude Code type `/ww-audit`; in any other assistant say:

```
Use White Whale Growth on this website.
```

That is all you need to remember. The first time it audits everything. After that, say what you want in plain words: "check again", "what next?", "fix it", "write the page", "did it work?". Typing `/ww-audit` alone on an audited site checks everything again and shows what changed (if the last audit is under a week old, it asks first).

Outside Claude Code the audit's separate reviewers and its skeptic run as your assistant's own helpers. Without helpers, one model does the roles one after another: it doubts itself less well, and the report says so.

## The seven skills

There is one command. The other six are picked up by the assistant when your wish calls for them; in Claude Code they are kept out of the `/` menu (other assistants may show all seven).

| Skill | In one sentence |
|---|---|
| `/ww-audit` | **Start here.** The one full audit: checks everything, says what to do first, leads on from there |
| `ww-fix` | Makes a change safely: separate branch, tests, your yes, live check, undo |
| `ww-content` | Plans and writes pages and articles from your own facts |
| `ww-backlinks` | Finds sites that should mention you and writes to them, only with your permission |
| `ww-local` | Google Maps: business profile and reviews |
| `ww-ai` | Whether ChatGPT, Gemini and Google's AI answers name you |
| `ww-progress` | Did it work: numbers, enquiries, reports |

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

## Ideas and tools

The report does not stop at what is broken.

- **Ideas for later:** what you could build next, on the site and off it, each with the reason the audit found for it.
- **How the winners build:** which sections competitors have and you do not, and how their strong pages differ from their other ones. With too few pages it says so instead of calling it a pattern.
- **Tools that would fill the gaps:** what to connect where something could not be checked, with its author, cost and where your data goes. Some are made by others, and we say so. Nothing is installed without your yes. The list: [`data/tools.json`](data/tools.json).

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
| Google Search Console and GA4 | your real searches, visitors, enquiries | no login of ours: a connector in your assistant's session (asked before use) or an export from Search Console: [`references/google-access.md`](references/google-access.md) |
| Bing Webmaster Tools | Bing searches, index, links | API key |
| Google Business Profile | profile data, reviews, prepared edits you paste | [`skills/ww-local/references/gbp-api-setup.md`](skills/ww-local/references/gbp-api-setup.md) |
| PageSpeed Insights | speed values | optional API key |
| Paid data providers | localised results, volumes, backlinks | `data/providers.json`; off until you set a spend cap |

## Inside

```
skills/      the 7 skills
agents/      4 audit reviewers, 1 skeptic, 1 writer, 1 editor
scripts/     the measuring and guarding tools (Python standard library only)
templates/   state folder, ready-made site pieces, schedules
references/  shared rules
tests/       unit tests and a fixture site, no network
```

Your project gets a folder `.white-whale-growth/` with business facts, the action log, approvals and score history. `out/` inside it (reports, e-mail drafts, addresses) is kept out of git.

## Status

Version 0.8.0 (before 0.5.0 the plugin was called twwa-growth; if you installed that one, remove it and install again). Scripts are covered by 226 unit tests (no network). The knowledge base is checked against Google's documents once a month. The instructions the model follows have been checked for broken commands but tried on one real website (without its source code), not yet on many real projects: treat the first results with care and report what goes wrong. Provider adapters and the Business Profile connector are built from vendor documentation and not all verified with a live call. See [`CHANGELOG.md`](CHANGELOG.md).

## Credits

The link-building tactics in `ww-backlinks` draw on the `link-building` skill in Corey Haines' [marketingskills](https://github.com/coreyhaines31/marketingskills) (MIT). Other checks restate ideas from [claude-seo](https://github.com/AgriciDaniel/claude-seo) (MIT), the `seo-growth` skill by AI Builder Club (MIT), [marketing-skills](https://github.com/kostja94/marketing-skills) (MIT), `unslop` (CC BY 4.0) and `unlazy` (MIT). The study of how competitors build their pages (`rivals.py`) takes up ideas from REA SEO by [Superdesign](https://github.com/superdesigndev/treg). None copied.

Tools the report may suggest belong to their authors: Google (Search Console, Analytics MCP, Chrome DevTools MCP), Microsoft (Bing Webmaster Tools) and Superdesign ([treg](https://github.com/superdesigndev/treg), REA SEO). They are linked, not included.

## Third-party services

- **Google data** comes from connectors you add to your assistant yourself (for example Google's official [Analytics MCP](https://github.com/googleanalytics/google-analytics-mcp)) or from files you export. The plugin has no Google sign-in; no secret, token or key ships with it.
- **Client data.** If you work for others, access they grant you and any processing agreement are your responsibility.
- Google, Google Analytics, Search Console and Google Business Profile are trademarks of Google LLC. This project is not affiliated with or endorsed by Google.

## License

[PolyForm Strict 1.0.0](LICENSE), from version 0.8.0 on. The source is open to read; it is not open source.

- **Allowed:** trying it, studying it and using it for yourself, without a commercial purpose. Charities, schools and public bodies may use it too.
- **Not allowed without our written permission:** using it for a business (your own or a client's), changing it, passing it on.
- **Want to use it commercially?** Write to hello@thewhitewhaleagency.com.

This summary does not replace the licence. Versions up to 0.7.0 were published under the MIT licence and stay under it. Made by [The White Whale Agency](https://github.com/The-White-Whale-Agency).
