# What every audit specialist returns

One file, `<audit dir>/findings-<agent>.json`, valid JSON, nothing else in it:

```json
{"agent": "code",
 "pillars_checked": ["code", "conversion"],
 "not_checked": [{"what": "form delivery", "why": "no test mailbox"}],
 "findings": [{"id": "code.form.no_error_state", "pillar": "conversion", "severity": "P2",
   "title": "The contact form fails silently",
   "detail": "When the mail service is down the visitor sees 'thank you' and the enquiry is lost.",
   "evidence": {"file": "src/pages/api/contact.ts", "line": 31, "snippet": "catch (e) { return ok() }"},
   "fix_hint": "Return an error and show the phone number."}]}
```

- `pillar`: technical, code, speed, content, conversion, visibility, authority, trust.
- `severity`: **P1** costs customers or visibility now (cannot be found, cannot contact, leaked secret). **P2** clearly holds the site back. **P3** worth doing. **info** for observations that need no change.
- `id`: `<agent>.<topic>.<problem>`, the same id for the same problem on several pages.
- `evidence`: at least one of `url`, `file` (+`line`), `snippet`, `value`. Quote what you saw. No evidence, no finding.
- `title` and `detail` in the language the report is written in, for a business owner: what happens to their customers, not jargon.
- `pillars_checked`: only areas you really examined. An unlisted area stays unscored, which is better than a score you did not earn.
- `not_checked`: everything you could not look at, and why.

Rules:
- Do not repeat what the scripts already found (`raw.json` → `findings`). Look for what a script cannot see.
- A problem is something this business should change, with a reason. Taste is not a finding.
- Fewer solid findings beat many weak ones: a verifier will try to disprove each.
