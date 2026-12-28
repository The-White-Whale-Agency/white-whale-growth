# Privacy Policy: White Whale Growth

Last updated: 28 December 2026

White Whale Growth is a plugin for AI assistants (such as Claude Code or Codex) that runs on your own computer. This policy covers the plugin. It does not cover any website.

## Who is responsible

Lupeikin Iaroslav Sergeyevich (sole proprietor, trading as The White Whale Agency), Ernst-Bauer-Weg 16, 89075 Ulm, Germany. Email: hello@thewhitewhaleagency.com

## In short

- We run no server for this plugin. The plugin sends us no tokens, no data and no usage statistics.
- The plugin has no Google sign-in of its own. Google data reaches it only through a connector you added yourself or a file you exported, and only read.
- What your assistant reads while working for you is processed by its provider (Anthropic for Claude Code, OpenAI for Codex, and so on) under your own account there.

## Google data

Since version 0.4.0 the plugin contains no Google sign-in, no OAuth client and no Google Cloud project of ours.

- **Search Console and Google Analytics 4.** If a connector for them is available in your assistant's session (one you added, for example Google's official Analytics server), the assistant asks you before using it and then reads, with your permission, search queries, pages, clicks, impressions, positions, and visit and key-event figures. Instead you can export files from Search Console and import them. The connector's own terms apply to the connector; a connector made by a third company sends the data through that company.
- **Google Business Profile.** Filled in by you from the profile, or read through access you already have. Of reviews the plugin keeps counts, ratings, dates and review IDs, not reviewer names or review texts.
- **Your own Google credentials.** If you have them in your environment already (for example through `gcloud`), the scripts can use them to read the same data directly. The plugin never stores them.

## Where data is stored

- Imported exports and connector results are saved as snapshots in the project's `.white-whale-growth/` folder. Use disk encryption (FileVault, BitLocker) on computers that hold client data.
- Reports and snapshots are saved in the folder of the website project you work on.
- Link outreach: contact addresses found on public pages, and your message drafts, are saved under `.white-whale-growth/out/`, which is kept out of git. The log of sent messages stores the company domain and a short hash of the address. You are responsible for having a lawful reason to contact someone, and for deleting addresses you no longer need.
- The audit reads your project's source files. Values that look like secret keys are shortened in its reports.
- The lead log in that folder refuses names, email addresses, phone numbers and message texts.

## Who else receives data

**The provider of your assistant.** The plugin works inside the assistant you choose. Google data the assistant reads is sent to that provider (for example Anthropic, OpenAI, Google, GitHub or SpaceX) and handled under the terms of your own account there. Turn off the setting that allows your data to be used for model training; for Claude: https://claude.ai/settings/data-privacy-controls

**Google.** Only if you use a Google connector or your own Google credentials: the data requests go to Google.

**Other services.** These are contacted only for the feature concerned. Most need a key or a setting from you:

| Service | What it receives |
|---|---|
| DataForSEO, OpenAI, Google Gemini, Perplexity (search and AI answer lookups) | the search terms or questions being checked, with the town or region. Terms can include ones you picked from your Search Console data |
| Bing Webmaster Tools, IndexNow | your site and page addresses |
| Google PageSpeed Insights and Chrome UX Report | the addresses of the pages being measured |
| Vercel | requests for your own project's web analytics |
| Internet Archive (Wayback Machine) | a domain name, to look up its first archived date |
| Your own mail tool, only if you connect one and approve a message | that message and its recipient |
| Websites being analysed (yours, competitors', pages that might mention you) | ordinary page requests from your computer, identified as white-whale-growth |
| GitHub, only if you set up the weekly run | the project files and the secrets you add there, under your GitHub account |


The audit report may name tools made by others that would fill a gap. Naming them sends nothing anywhere. If you install or connect one, its own terms apply.

## What we never do

We do not sell Google user data, use it for advertising or credit decisions, or use it to train AI models.

## Limited Use

White Whale Growth's use and transfer to any other app of information received from Google APIs will adhere to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the Limited Use requirements.

## Using it on someone else's data

If you read a client's Search Console, Analytics or Business Profile, you need the client's permission and any data processing agreement the law requires. Where we do this for our own clients, we act on their instructions (Art. 28 GDPR) to perform our agreement with them (Art. 6(1)(b) GDPR). The client can remove our access at any time.

## Keeping, deleting, withdrawing

- Connectors: remove them in your assistant; access you granted to any app can be withdrawn at https://myaccount.google.com/permissions
- Earlier versions (up to 0.3.0) stored a Google sign-in in `~/.config/twwa-growth/`. Delete `google-credentials.json`, `google-token.json` and `client_secret.json` there, and remove the app at the Google page above.
- Reports and snapshots stay on your computer or in your repository until you delete them.
- If you email us, we keep your message as long as needed to answer it and to meet legal retention duties.

## Your rights

Under the GDPR you can ask for access, correction, deletion, restriction, portability, and you can object. Write to the address above. You can also complain to a supervisory authority; ours is Der Landesbeauftragte für den Datenschutz und die Informationsfreiheit Baden-Württemberg.

## Changes

Changes are published in this file; its history is visible in the repository.
