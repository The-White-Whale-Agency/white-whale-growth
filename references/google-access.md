# Google data: Search Console, GA4, Business Profile

The plugin ships no Google login, no OAuth client and no Cloud project. It knows what to read and how to judge it; the data comes from tools Google or the user already provides. Search Console is the first-party truth about Google Search (P27 in `principles.md`); GA4 is a direction, because visitors who decline consent are missing.

## Where the data comes from, in this order

1. **A connector in the session.** Look at the tools available now for Search Console or Google Analytics (names containing `search_console`, `searchconsole`, `gsc`, `webmasters`, `analytics`, `ga4`, `run_report`). Prefer Google's own (for GA4: Google's official Analytics MCP, `googleanalytics/google-analytics-mcp`). A third-party connector (Supermetrics, Porter Metrics and others) passes the client's data through that company: use it only if the user installed it and says yes for this client.
   **Ask before the first use in a session**, naming the tool and the property: "May I read Search Console for example.de with <tool>?" Read only; never change a setting, user or property through a connector.
2. **An export from the interface**, when no connector is there or the user prefers it. The user downloads, you import.
3. **Nothing.** Then say plainly what is not known ("Search Console: nicht geprüft") and go on with what can be checked from the site itself. Never estimate a missing number.

Only if the user already has Google credentials in the environment (`GOOGLE_ACCESS_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS`, `gcloud`), the scripts read the APIs directly (`twwa_lib/google_auth.py`). Never set this up for the user and never suggest creating a Cloud project for it.

There is no official Google MCP server for Search Console as of 2026-12-21 (check at the monthly review, `docs/monthly-review.md`). Google's Analytics MCP needs a Google Cloud project with the Analytics Admin and Data APIs and application-default credentials: it is the user's decision whether to set that up.

## Search Console

**From a connector:** query the last 90 days ending 3 days before today, dimensions `page` and `query`, search type `web`. Save the rows (the API shape `{"rows":[{"keys":[page, query], "clicks", "impressions", "ctr", "position"}]}` or flat rows) to `.twwa-growth/in/gsc-rows.json`, then:

```
gsc.py snapshot --from-json .twwa-growth/in/gsc-rows.json --start <start> --end <end>
```

If the connector can, also save the generative AI report (`scope=generativeAi`, dimension `page`; clicks, impressions, CTR only, data from 2026-05-18) and pass it as `--ai-from-json`. If it offers `brandedClassification`, prefer Google's branded flag to the name guess.

**From the interface:** Performance → Search results → last 3 months → Export → CSV. The zip has `Queries.csv` and `Pages.csv` (no page × query pairs, so cannibalisation is not checked; the snapshot says so). Generative AI report → Export → pages.

```
gsc.py snapshot --from-csv Queries.csv Pages.csv --ai-from-csv <generative-ai-pages.csv>
```

Index status of single pages: URL Inspection in the interface (or the connector). Ask the user to check Settings → "Search generative AI control" once and record it in `config.checks.search_ai_control`.

## GA4

**From a connector** (Google's `run_report` or equivalent), same window as Search Console, three reports saved into one file:

```json
{"property": "properties/123456789", "start": "2026-09-20", "end": "2026-12-18",
 "channels":      "<dims sessionDefaultChannelGroup; metrics sessions, engagedSessions, keyEvents, totalUsers>",
 "landing_pages": "<dims landingPage; metrics sessions, engagedSessions, keyEvents, userEngagementDuration; filter channel = Organic Search>",
 "events":        "<dims eventName; metrics eventCount, keyEvents>"}
```

Each report is a list of flat rows or the API response as returned. Then `ga4.py snapshot --from-json .twwa-growth/in/ga4.json`. Set `thresholded` or `other_row` to true when the connector reports them. Free questions ("which landing pages bring calls on mobile") go straight to the connector; no snapshot needed.

**Without a connector:** skip GA4 for the snapshot and use the enquiry count (`leads.py`), which matters more anyway.

## Business Profile

Manual by default: `skills/twwa-local/references/gbp-api-setup.md`.

## Reading the numbers

- Search Console lags 2 to 3 days; both snapshots use the same window ending 3 days before today.
- **Impressions from 2025-05-13 to 2026-04-27 are inflated** (a Search Console logging fault; clicks are correct; history was not corrected). Snapshots and comparisons across that window carry a warning; compare clicks, not impressions, across it.
- Google updates (`data/google-updates.json`) inside a measuring window make "worked / did not work" unreliable (P29).
- AI Mode is counted inside the normal Performance numbers. The generative AI report shows AI Overviews and AI Mode separately, without position or queries.
- GA4 counts fewer visits than Search Console counts clicks whenever visitors decline consent (usual in Germany). `tracking_gap` is information, never a task.
- GA4 can hide small groups (`thresholded`) and fold rare rows into "(other)" (`other_row`): a flagged number is a floor.
- Key events exist only when someone set them up. Zero key events → `tracking_fix` first.
- Money pages are `config.site.money_pages`; only those are checked for "visits without an enquiry".

## Legal and privacy

- Access rests on the client's permission: the client adds the user's Google account to their Search Console and GA4, and can remove it at any time.
- Reading a client's data for the client is processing on the client's behalf (Art. 28 DSGVO). A third-party connector is a further processor: it needs the client's agreement too.
- Snapshots hold aggregates (pages, queries, counts), no user-level data, and live in the client's private repository. Exports in `.twwa-growth/in/` are deleted after import or kept out of git.
- This is a description, not legal advice.
