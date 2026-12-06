# Rules from the saved notes (2026-12-06). Each line has its reason; ids = row in handoffs/IDEAS-TABLE-2026-12-06.md
Prompt cache
- Never switch model or add/remove tools mid-chat: the cache is per model and prefix. Hand cheap work to a subagent or a new chat. (1)
- Hooks add text at the end of a turn, never edit the top of the prompt. (2)
- Measure money, not tokens: cached input costs about 1/20 of uncached; report cached vs uncached in the numbers. (37)
Smaller prompts
- Say where the thing is ("bug is in checkout.js"), so one file is read. (4)
- Prefer a CLI over an MCP server when both exist: MCP tool definitions cost tokens on every message. Turn off MCP servers a project does not use. (24, 63)
- Rules file under ~200 lines. Per line ask "could Claude learn this from the code?"; if yes, delete it. Step-by-step processes go into skills. (5, 6)
- No ALL-CAPS "never" without a reason and an alternative. A true never-event is a deny rule or hook, not prose. (8)
- Ask "why couldn't you find that without me telling you?", then add one line to an "Applied learning" section; one line per lesson. (12, 66)
Proof and checks
- Every correction becomes a check (test or hook), not another prose line. (13)
- Done means proven: show the real output, test result or screenshot before saying finished. (14)
- The builder never approves its own work: fresh-context reviewer or a second model. (15)
- One-way doors (send, delete, pay, publish, force-push) need the owner or a hard block. (16)
- Secrets (.env, SSH keys, licence keys) are protected by deny rules (docs/settings-deny-secrets.template.json; use `~/` or `//abs` paths, `/abs` is project-relative). (21)
- Code Mode (experimental) can rewrite line endings and cost more on renames: run `git diff --stat` after every edit made with it. (36)
Chat and agents
- After 2 failed corrections, /rewind or /clear and restate; your own failed attempts hurt more than unrelated text. (26)
- Effort: medium by default, high only for hard work. (27)
- Subagents only for bulk reading, parallel throwaway work, tool isolation, or a reviewer. Never one subagent per task type; never a subagent that spawns subagents. Repeated task types become skills. (29, 31)
- Never report "done" from a summary or a child session's claim: keep one list of every requested item and check each against files/git before saying done; name every item that is not wired. (owner rule 2026-12-06; `bin/tzledger.py` once built)
Outcome
- Ask whether the task should exist before automating it, and what moved (leads, views, money, bugs fixed) for the tokens spent. (54, 55)
Release
- Before real users: gradual rollout, rollback plan, monitoring; test two simultaneous users on anything with money, tickets or stock; never copy another company's product without permission. (58, 60, 61)
From the Claude Code docs sweep (handoffs/parts/research-result.md, 2026-12-06; read from docs by a subagent, UNVERIFIED by us, re-check with `tz radar`)
- Cache is an exact prefix: model, effort, fast-mode switches, MCP tool add/remove, compaction and Claude Code upgrades invalidate it; skills and hooks only append, so they are cache-safe. (A1)
- `/usage` shows the cache hit share and what caused misses; idle resends (background check-ins) cost too. (A2)
- Status line stdin has `prompt_cache` (warm, ttl, expires_at); a bar can read it for free instead of guessing the TTL. (A3, to wire later)
- A skill description is in context every turn (cap 1,536 chars): keep it short; `disable-model-invocation` hides it. (A4)
- Hook output is capped at 10,000 chars; plugin hooks using `../` outside the plugin fail since 2.1.335. (A5, A6)
- Memory/notes: small always-loaded index, save only what cannot be recovered from the code. (A8)
