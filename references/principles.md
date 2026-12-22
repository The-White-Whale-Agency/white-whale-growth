# Optimisation principles of White Whale Growth

What audits and task choices rest on. It is a knowledge base, not a list of orders: the model applies a
principle where it fits the site and its field, and names its number when it justifies a task.

Sources last checked: 2026-12-21 (P31: 2026-12-22). Checked once a month.

## How to read

Strength of evidence:

| Label | Means |
|---|---|
| **Google** | an official Google document (in brackets the page's "Last updated" date) |
| **Microsoft** | an official Bing or Microsoft document |
| **Test** | a controlled test with a control group |
| **Data** | an observation or correlation; cause not proven |
| **Survey** | expert opinion polled |
| **Opinion** | a post, an advert, advice without data |
| **Decision** | a decision of the plugin's owner; not a fact about search |

For Google Search, Google wins a dispute. Studies by vendors (Profound, Semrush, Ahrefs, Whitespark) do not
overrule a Google document; they add to it where Google says nothing.

## What we do

**P0. We optimise a website. Nothing else.** [Google + Decision]
SEO, GEO, AEO, AI SEO, SXO are names, born of fashion, for parts of one job. Google:
"optimizing for generative AI search is optimizing for the search experience, and thus still SEO".
Order of goals:
1. **The site is found organically**: ordinary Google results, Google's AI answers (AI Overviews, AI Mode),
   maps, other AI assistants (ChatGPT, Copilot, Perplexity, Gemini).
2. **What matters to the client on the site itself**: enquiries and calls, sales, speed, ease of use, whatever
   they asked for (`business.json` → `goals`).

Every task belongs to one of five layers and names it:

| Layer | Question | Where the work is |
|---|---|---|
| 1. Access | Can search read and show the page? | code, server, robots, Search Console |
| 2. Best answer | Does this page answer a person better than others do? | texts, photos, structure, internal links |
| 3. Known | Do other sites, platforms and maps know the business? | links, mentions, map profile, platforms |
| 4. Convert | Does a visitor become a customer? | path to the enquiry, trust, speed |
| 5. Measure | Did it work, and how do we know? | Search Console, analytics, AI samples |

Sources: [AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation); owner decision 2026-12-21.

## Basics

**P1. There is no secret to first place.** [Google]
Do not spend time on: meta keywords, keywords in the domain or path (hardly any effect), an "ideal" text
length, the number and order of headings, a "duplicate content penalty". E-E-A-T is not a ranking factor.
Useful, unique content matters most.
Source: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01)

**P6. Do not promise fast results.** [Google + Data]
An effect takes from hours to months. Draw conclusions no earlier than after several weeks.
Of 633 new articles, the first impression came after 10 days on average, the first week on page one after
154 days ([Murkuz](https://murkuz.com/research/how-long-does-it-take-to-rank), excerpts; English software
sites). Of random new pages, 1.74 % reached the top 10 within a year
([Ahrefs](https://ahrefs.com/blog/how-long-does-it-take-to-rank-in-google-and-how-old-are-top-ranking-pages/), excerpts).
Nobody can guarantee first place; Google says so too
([Do you need an SEO](https://developers.google.com/search/docs/fundamentals/do-i-need-seo), 2026-06-05).

## Layer 1. Access

**P2. First the page must be reachable and indexed.** [Google]
Check URL Inspection, the sitemap and internal links before any work on the text. To appear in Google's AI
answers a page must be indexed and allowed to show a snippet: there is no separate index "for AI".
Sources: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01);
[AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02)

**P5. Do not shut yourself out of AI by accident.** [Google]
- "Search generative AI control" must be on in the Search Console settings: without it the site does not appear
  in Google's AI answers.
- `Google-Extended` in robots.txt does not affect Google Search, but blocking it removes the site from the Gemini
  app's answers (grounding). Do not block by default; only when the client wants it.
- From 2027 Google plans to read the shared token `__usage_ai-training` (an opt-out from AI training for all
  providers). It is about training, not search.
- Do not block `Google-Agent` (an agent acting for a user) when the business wants orders and bookings from agents.
Sources: [Google-Extended](https://developers.google.com/crawling/docs/google-extended) (2026-11-24);
[AI training control](https://developers.google.com/search/blog/2026/10/ai-training-control) (2026-10-30);
[Crawling changelog](https://developers.google.com/crawling/docs/changelog) (2026-11-17, Google-Agent)

**P18. Links that search can see.** [Google]
For Google a link is `<a href="...">` with a real address. Links made with `onclick`, `<span>` or `javascript:`
are unreliable. A link inserted by a script: check it in the rendered HTML. The canonical on JavaScript sites:
the same as in the source HTML, or none in the source HTML. Do not put `noindex` in the source HTML when the
page may have to be indexed.
Sources: [Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) (2025-12-10);
[Docs updates, December 2025](https://developers.google.com/search/updates)

**P19. Technical order without fanaticism.** [Google]
The site works well on a phone, loads fast, and its main content is easy to tell from the rest. Duplicates break
no rule, but reducing them is worthwhile (redirect or canonical). Addresses no longer needed answer 404 and leave
the sitemap; do not redirect a 404 to the home page or block it in robots.txt. Perfectly valid HTML is not needed.
Sources: [AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Docs updates, 2026-11-27](https://developers.google.com/search/updates)

**P30. Other AI systems read their own index.** [Microsoft + Data]
Copilot and Bing partners' search features rest on Bing's index: verify the site in Bing Webmaster Tools, submit
the sitemap, use IndexNow on every release. Bing Webmaster Tools has an AI Performance report (citations in
Copilot). Answers of ChatGPT, Perplexity and Gemini change from run to run: measure the share of mentions across
several tries, not a "position".
Source: [Bing, AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/) (2026-02-10)

## Layer 2. Best answer

**P3. Not a commodity: your own.** [Google]
The strongest lever for both results and AI answers. Commodity content ("7 tips for buyers") retells common
knowledge. Own content: projects, numbers, photos from the site of work, a case analysed, a specialist's opinion,
your own test. Google: such content "likely influence your website's presence in generative AI search in the
long run more than any of the other suggestions". Keep facts fresh.
Sources: [AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation)

**P4. Nothing special "for AI" is needed.** [Google]
Google Search does not use llms.txt or similar files (they neither harm nor help). There is no need to cut text
into "chunks", rewrite it "for machines", chase every wording of a query or add special markup. Structured data
is not required for AI answers; it is for rich results. FAQ rich results were removed on 2026-05-07.
Source: [AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02)

**P7. Keywords: from a word to a sentence.** [Google + Decision]
A single word (`SEO`, `Dachdecker`) is only a topic, not the target of a page. People type at least two to four
words ("Dachdecker Potsdam Kosten") and whole sentences into AI ("I am looking for a roofer in Potsdam who also
fits solar panels"); a query in AI Mode is on average three times longer than an ordinary one. Method:
1. Collect single topic words: service, product, problem, place, words for price and time.
2. Build phrases and whole questions from them the way customers say them; check against Search Console,
   suggestions and customers' questions that people really search so.
3. Group by need: one need = one strong page, and all its phrases and questions are answered inside it
   (sections, answers in the text).
Google understands synonyms and meaning, so there is no need to chase every wording (P8). The December 2026
update concerned, among other things, long and complex questions; that is not a promise of protection.
Sources: [Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation);
[status of the update](https://status.search.google.com/incidents/AXrqxXXdtSjj3672ux7X); owner decision 2026-12-21.

**P8. Do not make a page for every variant of a question.** [Google]
Separate pages for every wording, or for the fan-out queries of AI, are named by Google as scaled content abuse,
"no matter how it's created". The spam rules apply to AI answers too (since 2026-05-15). Extend existing pages
first.
Sources: [AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02);
[Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23)

**P20. Few strong pages beat many weak ones.** [Google + Decision]
Google assumes a new page is as good as the rest of the site: weak pages pull the whole domain down. Spam by
Google's rules: town pages that funnel to one page (doorway); a block listing towns "for ranking" (keyword
stuffing); many similar pages made for queries (scaled content).
How we work:
- Every page is needed by a person and gives something no other page of the site gives.
- Local business: a town page only where there is real work and proof (projects, photos, times, people): gates
  B, C and D in `references/gates.md`. Usually one to five towns, not a hundred. The rest of the service area is
  named once on the service page or an "area served" page, without lists written for search.
- Weak old pages are merged or removed (gate H), not multiplied.
Sources: [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23);
owner decision 2026-12-21.

**P9. A new domain starts with narrow queries.** [Opinion]
Service + town, prices, a customer's specific problem. "Domain Authority" is a third-party metric; its vendors
have no Google ranking data
([Third-party SEO](https://developers.google.com/search/docs/fundamentals/third-party-seo), 2026-06-05).
Look at the real competitors for the specific query.
Source: advice from another web developer (2026-12-03) and Claude's review. Not checked on own data.

**P10. Update what is already near the top.** [Data]
Pages at positions about 5 to 20. In 59 updates clicks rose for 7 in 10 and fell for 1 in 4
([Search Engine Land](https://searchengineland.com/scale-seo-content-updates-claude-code-483862), excerpts; one
author, before and after). Do not rewrite a whole page that works. Since 2025-12 Google mentions "smaller" core
updates: improvements may take effect between the big ones too.

**P11. Title and description: clear and accurate.** [Google + Data]
The title is unique and describes the page, for a local business with the town and the company name. The meta
description is short and its own for every page. Google rewrote titles of 51 to 60 characters least often
([Zyppy 2022](https://zyppy.com/seo/google-title-rewrite-study/), excerpts). Emoji and cutting out synonyms did
harm in tests ([test overview](https://wkndagency.com/blog/seo-experiments/), retold).
Source: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01)

**P21. Own photos and video next to the text.** [Google]
Sharp own photos next to the text they belong to, with a descriptive alt. One in five searches in AI Mode uses
voice, a photo or a document (Lens, Circle to Search): a photo of a detail, a fault or a result with the
explanation beside it has a chance there. The image for search results is set by og:image and schema.org.
Sources: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01);
[Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation);
[Docs updates, 2026-03-02](https://developers.google.com/search/updates)

**P12. Internal links to important and "lonely" pages.** [Google + Test]
Every page that matters gets at least one link from another page of the site, in context, from the text. There is
no limit on the number of links ("no magical ideal number … if you think it's too much, then it probably is");
the more links a page has, the less each weighs (Mueller). Do not put every page in the footer or link
"everything to everything". +25 % on a large shop's categories after adding links
([SearchPilot](https://www.searchpilot.com/resources/case-studies/seo-split-test-lessons-increasing-internal-linking), excerpts).
Source: [Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) (2025-12-10)

**P13. Link texts vary by meaning, without stuffing.** [Google + Data]
The anchor describes the target page, reads without context, is not "click here". Stuffing anchors with every
keyword breaks the spam rules. Do not chain links one after another. Variety of internal anchor texts goes with
traffic ([Zyppy, 23 million links](https://zyppy.com/seo/seo-study/), excerpts).
Source: [Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) (2025-12-10)

**P31. Link out to what you trust.** [Google]
A link to another site, for example to the source of a statement, "can help establish trustworthiness". Link
where it helps the reader, say in the link text and the words around it what is there, and only to pages you
trust. No `nofollow` on every external link: use it when you do not trust the page. A paid link carries
`sponsored` or `nofollow`, a link added by visitors `ugc` or `nofollow`. A link given in return for a link is
link exchange (P22). What we do not know: Google names no ranking gain for the page that links, so never promise one.
Sources: [Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable) (2025-12-10);
[SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01)

## Layer 3. Known

**P22. Links from other sites: the more real ones the better; fake ones harm.** [Google]
There is no cap on earned links. They come from partners, suppliers, customers, chambers and associations, the
press, round-ups, trade directories, and own data and research that people want to cite. Link spam by Google is
more than domain networks:
- buying or selling a link (for money, goods or services) without `rel="sponsored"` or `nofollow`;
- excessive link exchange, "partner" pages for cross-linking;
- automated programs and services that create links;
- guest articles and press releases with optimised anchors;
- weak directories and bookmarks, widget and footer links on other sites, forum signatures.
A paid article in a magazine (also a large one, such as a "contributor" piece or advertorial) is legal when
labelled: the link is `sponsored`/`nofollow`, the value is reach and trust, not rankings. "Known from" logos from
paid pieces must be presented honestly (risk under § 5 UWG in Germany). Since 2026-04 Google may apply manual
actions after spam reports: a competitor's report is real. "You should never have to link to an SEO."
Sources: [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23);
[Do you need an SEO](https://developers.google.com/search/docs/fundamentals/do-i-need-seo) (2026-06-05);
[Docs updates, 2026-04-14](https://developers.google.com/search/updates)

**P23. Take part in the conversation: platforms and mentions, honestly.** [Google + Data]
Google's AI answers show what is said about a business in blogs, videos, social networks, forums and reviews.
Taking part is possible and needed, but in your own name; secretly paid praise is "not authentic" and does not
help. LinkedIn is one of the domains AI cites most: number 1 for professional queries in 6 AI systems
([Profound, 2026-03](https://www.tryprofound.com/blog/linkedin-is-the-most-cited-domain-for-professional-queries-in-ai-search),
1.4 million citations), number 2 after Reddit at Semrush
([retold](https://almcorp.com/blog/linkedin-ai-search-citations-2026/)); noticeably lower at Ahrefs (another way
of counting). LinkedIn links are nofollow according to industry sources: the value is the mention and AI
visibility, not link strength. It weighs more in B2B; for trades, the map profile and reviews weigh more: decide
by field. YouTube, Instagram, TikTok and X can be connected to Search Console as platform properties; LinkedIn
cannot.
Source: [Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation)

**P24. Favorites and Search profile.** [Google]
The "Favorite" button on a site: whoever added it sees the site more often in results and AI answers (with a
badge). A Search profile gathers site, social accounts and videos in one place. Useful for sites with regular
readers; usually secondary for a local trade.
Source: [Danny Sullivan, 2026-12-01](https://developers.google.com/search/blog/2026/12/the-ai-search-conversation)

**P14. Maps: relevance, distance, prominence.** [Google]
Complete and correct data, true opening hours (holidays included), photos, answers to reviews. Google's AI
answers take data on a local business from the Business Profile, on goods from Merchant Center.
Sources: [Local ranking](https://support.google.com/business/answer/7091?hl=en);
[AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) (2026-12-02)

**P15. Category, hours and services in the Business Profile.** [Survey]
In a survey of 47 experts: the primary category came 1st, "open at the time of the search" 5th, services from
Google's list 22nd ([Whitespark 2026](https://whitespark.ca/local-search-ranking-factors/), excerpts).
State true hours only.

**P17. Do not change the company name or hours for ranking.** [Survey + Google rules]
Keywords in the profile name weigh heavily in the Whitespark survey, but the name must be the real one. Fake and
incentivised reviews are forbidden for review snippets too (2026-07-24).
Sources: [Whitespark 2026](https://whitespark.ca/local-search-ranking-factors/) (excerpts);
[Docs updates](https://developers.google.com/search/updates) (2026-07-24)

## Layer 4. Convert

**P25. A visitor must quickly understand what to do.** [Google + Opinion]
SEO by Google also means helping a person decide whether to visit: an accurate title and snippet. On the page:
what, for whom, where, the price or how it is built, proof, phone and form visible at once. Intrusive adverts and
pop-ups get in the way. The rest about conversion is agency experience, not Google documents.
Source: [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide) (2026-12-01)

**P26. The second priority: what matters to the client.** [Decision]
Once the site is found, work on what the client called important (speed, design, online booking, a separate
section). Record it in `business.json` → `goals` and place these tasks after those of layers 1 to 3, unless the
client decides otherwise.
Source: owner decision 2026-12-21.

## Layer 5. Measure

**P27. Search Console is data from Google itself.** [Google]
Third-party tools do not see Google's ranking data and guarantee nothing; their "forecasts" are only forecasts.
Rely on Search Console; call third-party numbers estimates.
Source: [Third-party SEO](https://developers.google.com/search/docs/fundamentals/third-party-seo) (2026-06-05)

**P28. What Search Console shows, and its traps.** [Google]
- AI Mode is counted in the normal Performance numbers; a separate "Generative AI" report shows impressions,
  clicks and CTR in AI answers (clicks since 2026-12-01; via API `scope=generativeAi`, data from 2026-05-18). It
  has no positions or queries; "Insights" shows query groups and impression share.
- There is a branded-query filter and a "multimodal" type (Lens, Circle to Search).
- **From 2025-05-13 to 2026-04-27 impressions are inflated** (and with them CTR and position); clicks are
  correct; old data was not fixed. Do not compare impressions across that boundary.
Sources: [SC API, 2026-12-09](https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms);
[Insights, 2026-12-01](https://developers.google.com/search/blog/2026/12/search-generative-ai-insights);
[SA API, 2026-11-16](https://developers.google.com/search/blog/2026/11/search-analytics-api-update);
the impressions fault: [Search Engine Roundtable](https://www.seroundtable.com/google-search-console-fix-data-logging-issue-41260.html) (retelling Google's data anomalies page).

**P29. Google updates: do not confuse them with our effect.** [Google]
2026 had four core updates (March, May, November, December) and five spam updates; January 2027 is already
announced. Google advises comparing a full week after an update ends with a week before it began. When a task's
window overlaps an update or holidays, mark "worked / did not work" as unreliable.
Sources: [Status Dashboard](https://status.search.google.com/products/rGHU1u87FJnkP6W2GwMi/history);
[SEJ, 2026-12-18](https://www.searchenginejournal.com/google-december-2026-core-update-complete/602140/)

## What not to do

**P16. Do not game.** [Google]
Empty content at scale, doorway pages, stuffed keywords and town lists, hidden text, cloaking, an old domain
bought for its strength, other people's content on a strong domain for ranking (site reputation abuse), link spam
(P22), back-button hijacking, bots and faked clicks, fake reviews and mentions.
Source: [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies) (2026-11-23)

## Adding a principle

1. Never reuse a number. Do not delete an outdated principle; mark it "withdrawn" with the reason.
2. Every entry has: what to do, the strength label, a source with link and date, and what we do not know.
3. No source, no principle. Adverts and posts go in as "Opinion" until checked.
4. After measurements on your own sites, add the result to the principle.
5. Update the check date; check once a month.
