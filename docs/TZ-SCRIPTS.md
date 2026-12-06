# TZ helper scripts (2026-12-06)
- `bin/tzradar.py run|seed|list|due`: reports new releases/commits/licence changes of 17 watched repos plus Claude Code changelog items about hooks/skills/cache/compact/code mode; never installs; non-permissive licence change prints STOP COPYING.
- `bin/tzautolog.py status|on|off|once|log|suggest`: one log (`~/.claude/token-zombie/auto.log`), once-per-event reminders, one-line off switch per automation (read-only ones ON, file-changing/spending/looping ones OFF), plain chat-suggestion texts.
- `bin/tzcache.py [--nudge|--hook]`: cache timer; `--nudge` prints one deduped line when cache has under 5 min left or is cold on a chat over 50k tokens; `--hook` wraps it as UserPromptSubmit context.
- `bin/tzdiffcheck.py [--repo D] [--staged] [--max-total N] [--max-file N]`: after edits, flags CRLF/LF rewrites and huge diffs (exit 1 on problems).
- `bin/tzmoney.py [transcript] [--json]`: cost in money, split into uncached input, cache reads, cache writes, output, and what the chat would cost without caching (EST list prices from tzprice).
- Test: `bash tests/test_tzscripts.sh` (free, fake gh, temp repo).
