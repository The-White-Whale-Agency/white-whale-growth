# Changelog

## 0.8.0 (2026-12-29)

- **How the winners build** (`rivals.py`, free): sections competitors have and you lack, what they changed in the last year, and how their strong pages differ from their other pages. A difference is called a pattern only from 30 pages on. The idea comes from REA SEO by Superdesign; the code is ours.
- The market reviewer sorts the pages AI answers quote by kind and marks lists whose author ranks their own product first.
- **New licence: PolyForm Strict 1.0.0** instead of MIT. Free to try and study for yourself; commercial use needs our permission. Versions up to 0.7.0 stay under MIT.

## 0.7.0 (2026-12-28)

- **Ideas for later:** the report now says what could be built next, on the site and off it (LinkedIn, video, directories, partners, reviews). An idea without a reason from the audit is not shown, and ideas do not change the score.
- **Tools that would fill the gaps:** where something was not checked, the report names a tool for it, with its author, cost and where your data goes (`data/tools.json`). Nothing is installed or connected without your yes. Tools made by others are credited and linked, not copied.

## 0.6.1 (2026-12-22)

- **Links to other sites** (principle P31): when to link out, how to mark paid and visitor links, and that no ranking gain is promised for it.

## 0.6.0 (2026-12-22)

- **Seven skills, one command.** `ww-growth` is merged into `ww-audit`: one full audit that is also the way in. Start with `/ww-audit`; `/ww-growth` no longer exists.
- The other six skills no longer show in Claude Code's `/` menu (`user-invocable: false`). The assistant still picks them up by itself: say what you want in plain words.
- The README now starts with what stands behind the plugin and an animated overview.

## 0.5.0 (2026-12-22)

- **New name: White Whale Growth** (was twwa-growth). The plugin is `white-whale-growth`, the marketplace `white-whale`, the repository moved to `The-White-Whale-Agency/white-whale-growth`.
- The eight skills and the helpers start with `ww-` instead of `twwa-`; start with `/ww-growth`.
- New data folder `.white-whale-growth/`. A project that already has `.twwa-growth/` keeps using it.
- Still read from older projects: `TWWA-SCOPE.md`, approvals by role `twwa`, `[twwa:<id>]` commits and `twwa/<id>` branches, `twwa_sends`, `data-twwa-shared`. The form test sends the old and the new flag, so a handler installed earlier does not mistake it for a real enquiry.
- Also renamed: the scripts (`ww_state.py`, `ww_actions.py`), the variables `WW_*`, branches `ww/<id>`, the commit tag `[ww:<id>]`, the approval role `operator`, the sender `agency`.
- **Upgrading from 0.4.x:** remove `twwa-growth` and its marketplace, then install again as the README says.

## 0.4.1 (2026-12-22)

- **No longer only for Claude Code:** a shared `plugin.json` (Agent Plugins 1.0.0) lets Codex, ChatGPT, GitHub Copilot, VS Code, Antigravity, Grok Build and other tools load the plugin; install steps are in the README. Tried in Claude Code and Codex.
- Skills say how to find the scripts without Claude Code's path variable, and what to do when the assistant has no named helpers. Printed commands now carry the real script path.
- Fixed: five of the eight skill headers were not valid YAML, so a strict tool would have skipped those skills.
- **Customers' questions:** `leads.py question` keeps what people ask on the phone or in chat, without names or contact data; `opportunities.py coverage` lists the questions a target page does not speak about. Answers go inside the page about that need, and "what does it cost?" gets real figures or is left to the owner.
- **The knowledge base is in English** (`references/principles.md`); numbers, sources and dates are unchanged.
- **Cleaner reports:** action states and opportunity texts follow the report language, the trust area is no longer called safety, and internal names no longer appear.
- A missing contact form is a minor point when a phone or WhatsApp link is on the page.
- A business that appears for none of its money searches is now a finding, so visibility cannot score as clean.

## 0.4.0 (2026-12-21)

- **One job: optimisation.** SEO, GEO, AEO and SXO are treated as parts of one job. First goal: being found organically (Google, its AI answers, maps, other assistants). Second: what the client wants from the site. Every task names one of five layers: access, best answer, known, convert, measure.
- **Knowledge base rewritten from Google's current documents** (`references/principles.md`, P0 to P30, each with source and date): the AI optimization guide, spam policies (scaled content, doorways, link spam, back-button hijacking, site reputation, spam reports leading to manual actions), link best practices, the Search Console API additions, Google-Extended, Google-Agent and the planned AI-training token.
- **Searches from single words to sentences:** topic words become the phrases and questions people really type; one need = one strong page. `keywords.json` clusters now take `seed`, `phrases` and `questions`; older `queries` still work.
- **Few strong pages:** town pages only where the business has real work and proof; no lists of towns. New site-wide checks: near-duplicate pages, town lists, blocks of "service + town" links (`site_audit.py`), back-button traps (`code_scan.py`).
- **Backlinks:** no cap on earned links; Google's full link-spam list applies. Paid articles allowed only labelled (`sponsored`/`nofollow`), "known from" logos honest. LinkedIn and other platforms counted as mentions for AI answers.
- **No Google login of our own.** `google_login.py`, `google_connect.py`, the bundled Analytics MCP launcher and `.mcp.json` are gone. Search Console and GA4 data come from a connector in the session (asked before use) or an export: `gsc.py snapshot --from-json / --from-csv`, `ga4.py snapshot --from-json`. Business Profile is filled by hand and edits are pasted by the user. Own credentials in the environment still work.
- **Search Console data in full:** Google's own branded flag, the generative AI report (AI Overviews and AI Mode clicks, impressions, CTR), web multimodal (Lens, Circle to Search).
- **Honest measuring:** `data/google-updates.json` lists core and spam updates and the Search Console impressions fault (2025-05-13 to 2026-04-27). Snapshots carry warnings; verdicts lower their confidence when a Google update falls inside the window, and compare clicks across the fault.
- **New detectors:** content decay (pages losing clicks), branded vs non-branded clicks, generative AI totals.
- **Monthly source check:** the knowledge base is compared with Google's documents once a month; there is no watcher script.
- **Fewer false findings** (found by auditing a real site): unknown business facts are no longer a name/address mismatch; a subtype of `LocalBusiness` fits an unknown trade; sitemap pages that no link reaches are fetched instead of called missing; saying there is no guarantee, FAQ questions and legal texts are not advertising claims; repeated terms pages are not thin copies.
- The build research and design notes are no longer part of the repository.
- Upgrading from 0.3.0: delete `~/.config/twwa-growth/` (old Google sign-in files) and remove the app at myaccount.google.com/permissions.

## 0.3.0 (2026-12-07)

- **For any business and country.** Town, phone and WhatsApp rules apply to local businesses; German law rules to German and Austrian sites. English and Russian buttons and form questions are understood.
- **Eight commands instead of sixteen:** `twwa-growth`, `twwa-audit`, `twwa-fix`, `twwa-content`, `twwa-backlinks`, `twwa-local`, `twwa-ai`, `twwa-progress`.
- **A much bigger first audit:** new source-code scan (`code_scan.py`), whole-site crawl up to 500 pages, the project's own tests, four specialist reviewers and a skeptic, one scored report in English, German or Russian with progress since the last audit (`audit.py`).
- **Backlinks:** `backlinks.py` qualifies pages that could mention you and guards outreach: nothing is sendable without the user's yes to that exact text.
- Without a scope file the agency tariffs no longer limit anything.
- An approval given in the conversation can be recorded (`--channel chat`).
- Not yet run on a real project end to end with the reviewers.

## 0.2.0 (2026-12-04)

- Planning is led by the model: `plan.py candidates` lists every possible action with its numbers, `plan.py decide` checks the pick against the hard rules and remembers it. `plan.py rank` is gone.
- New knowledge base `references/principles.md`: what the choice rests on, with sources and evidence strength.
- Long and question queries from Search Console, including German compounds with a price word.
- New checks: empty hours or services in the Business Profile, the Search generative AI control (manual), one repeated link text on a money page.
- A mode for sites with little data.
- Fixed: only the first opportunity of each kind could enter a cycle; a search query containing `$(...)` could run a shell command through a printed propose line.
- Actions are linked to their candidate (`twwa_actions.py propose --candidate`), and the pages they change are passed on, so the one-edit-per-page cap and the before/after measurement see them.
- Not yet run on a real client. How stable the model's picks are between runs has not been measured.

## 0.1.2 (2026-12-03)

- The plugin no longer looks for an OAuth client inside its own folder (`config/oauth_client.json`). The private team copy is discontinued: on each computer put your client file at `~/.config/twwa-growth/client_secret.json` once.
- `PRIVACY.md` rewritten: whose Google app you sign in through, what is stored and every service that receives data.

## 0.1.1 (2026-12-02)

Security review before release:

- Keys and tokens are no longer forwarded when a redirect leaves the host.
- Business Profile sign-in uses the same protected flow (PKCE, state) and writes the token file private from the start.
- Weekly workflow: plugin pinned to a commit, secrets passed as environment variables, one service account per client.
- Outside text (competitor pages, reviews, queries) is declared data, never instructions.
- Google Analytics MCP dependencies are frozen by date; the token check no longer puts the token into a URL.
- `PRIVACY.md` added.

- `google_login.py login` needs no arguments: it finds the OAuth client (`TWWA_GOOGLE_CLIENT`, `~/.config/twwa-growth/client_secret.json`, or `config/oauth_client.json` in a private copy) and opens the browser.
- The Google Analytics MCP starts through `scripts/ga4_mcp.py` (`uv run`), so it no longer depends on `HOME`, which Windows usually lacks.
- One Google login for Search Console and GA4 (`google_login.py`: loopback sign-in with PKCE, read-only scopes, login file outside every repository, shared with the Google Analytics MCP). Service accounts still work for unattended runs.
- GA4 connector `ga4.py` (properties, web streams, reports, normalised snapshot with data-quality flags) and `google_connect.py` (`inventory` across all clients, `discover --write` per client).
- Official Google Analytics MCP shipped in `.mcp.json`, pinned to `analytics-mcp@1.1.0`, read only.
- `opportunities.py` joins GA4 with Search Console: missing key events, money pages with visits but no enquiry, low engagement, and the Search Console vs GA4 gap as information.
- `references/google-access.md`; onboarding and measurement skills updated. 20 new tests (74 in total). Not yet run against a real property.

## 0.1.0 (2026-11-17)

First version.

- Entry skill `/twwa-growth` with modes check, onboard, teardown, plan, run, weekly, report and status, and 15 focused `/twwa-*` skills.
- SERP teardown: winners per target query in organic results, the map pack and AI answers, gap score, winnability, backlog.
- Provider-agnostic data layer with a registry and capability matrix.
- Google Business Profile connector with reads across all accessible profiles and writes behind the approval gate.
- Page pipeline with gates A to H, claim provenance and a German copy-quality gate.
- Action log with hypotheses, measurement windows, control pages and verdicts; approvals bound to a content hash; kill switch and one-command rollback.
- Regression guard, internal link graph, cannibalisation check, entity consistency check.
- Scheduled monitors: self-crawl, ranks and grid, AI panel, bot logs, competitor changes.
- German monthly report led by qualified Anfragen; free check for prospects.
- Agency-level learning log outside client repositories.
- Connectors: Search Console, Bing Webmaster, PageSpeed/CrUX, Vercel, Google Business Profile (OAuth, reads, gated writes, manual template fallback).
- Provider adapters implemented from documentation (not yet live-verified): DataForSEO (organic, maps, volumes, backlinks), OpenAI, Perplexity and Gemini (AI answers), Wayback (domain age), manual and agent-search imports.
- Outreach can be sent by the client or by the agency (with a recorded written mandate); `offsite.py send-check` enforces the German channel rules before every send. The plugin itself never sends.
- 54 unit tests on a fixture site, including an end-to-end teardown from a manual observation.
