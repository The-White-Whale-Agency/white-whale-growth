# Claude Code routine: weekly White Whale Growth loop

Schedule (e.g. `/schedule`): every Monday 06:00 Europe/Berlin, in the client repo.

Prompt:
> Run the skill `ww-progress` (the weekly check) for this repo. Do not ship, merge, push, deploy, send messages or write to the Business Profile. Paid data calls only within `spend.monthly_cap_usd`. End with the weekly digest and at most one question for the owner.

Settings: no `--dangerously-skip-permissions`; allow `python3 *white-whale-growth/scripts/*` and read-only git; deny `git push`, `vercel`, network writes.
