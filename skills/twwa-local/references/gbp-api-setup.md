# Business Profile: working without the API (default)

The plugin has no Google login of its own. The normal way:

- **Read:** `gbp.py template`, fill it from the profile (Google Maps, signed in as owner or manager), `gbp.py snapshot --from-file <file>`. Unknown values stay `null`, never guessed. A Business Profile connector in the session, if one exists, may fill the same file; ask the user before using it.
- **Write (reply, post, hours, services):** prepare the text, run `gbp.py reply|post|update ... --action <id>` without `--execute`: the dry run lints and gates it and prints the exact text. The user pastes it into the profile, then `twwa_actions.py ship <id> --by-human "<name>"`.

## Optional: the API, if the user already has access

Only when the user has, on their own, Business Profile API access approved by Google (a Cloud project, the "Application for Basic API Access", about 14 days review; 0 QPM in the quota page means not approved, 300 QPM means approved) and credentials in the environment (`GOOGLE_ACCESS_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS`, or `gcloud auth application-default login` with the `business.manage` scope). Then `gbp.py accounts`, `locations`, `snapshot` and `--execute` writes work. Never set this up on the user's behalf.

Limits: 300 QPM, 10 edits per minute per profile. The Q&A API was discontinued on 2025-11-03. Name, address and map pin are changed by a human only.
