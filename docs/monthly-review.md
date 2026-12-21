# Monthly review

Once a month the owner and Claude check what changed at Google and in the field, and update the
plugin. No watcher script: this list is the routine. Last review: 2026-12-21.

## 1. Read, in this order

| What | Where | Look for |
|---|---|---|
| Documentation changes | https://developers.google.com/search/updates | new or changed rules, removed features, new structured data |
| Crawling changes | https://developers.google.com/crawling/docs/changelog | robots.txt, new crawlers and agents, AI controls |
| Ranking updates | https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history | core and spam updates with dates (feed P29 and `data/google-updates.json`) |
| Blog | https://developers.google.com/search/blog | Search Console features, API changes, guidance |
| Core documents | Starter Guide, Spam policies, AI optimization guide, Link best practices | the "Last updated" date; if newer than in `references/principles.md`, read the page again in full |
| Search Console API | https://developers.google.com/webmaster-tools/v1/searchanalytics/query | new dimensions, filters, `type` and `scope` values |
| Bing | https://blogs.bing.com/webmaster | AI Performance report, IndexNow |
| Field | Search Engine Land, Search Engine Journal, Search Engine Roundtable | data bugs, studies; label them Data or Opinion |

## 2. Change the plugin

1. `references/principles.md`: update the affected principles (date, quote, label), add new ones with a new number, mark outdated ones "отменён". Update "Последняя проверка".
2. `data/google-updates.json`: add the core and spam updates with start and end dates.
3. Scripts and skills that depend on a changed rule (search the repo for the principle number).
4. `CHANGELOG.md`, version bump (`references` of the release in the memory note), tests, push.

## 3. Write down

One line per review in the table below: date, what changed, what we changed.

| Date | Google changed | We changed |
|---|---|---|
| 2026-12-21 | Dec 2026 core and spam updates; SC API `scope=generativeAi`, `brandedClassification`, `webMultimodal`, `filterLists`; Google-Extended page; AI training token; Google-Agent; spam reports may lead to manual actions; back-button hijacking policy | knowledge base rewritten around optimisation and five layers (0.4.0) |
