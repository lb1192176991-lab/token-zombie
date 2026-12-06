---
name: tz-cache-habits
description: Prompt-cache and session habits that cut cost: stable prefix, no mid-chat model or tool switch, cache timer, clear or rewind rules, effort level. Use when a chat is long, cost is high, or before switching model, tools or task.
license: MIT
---
# tz-cache-habits
Own wording. Sources: handoffs/3-token-habits-prompt-cache-2026-12-06.md, save-usage-limit-setup-prompt-2026-12-06.md, 39-claude-code-tricks-2026-12-06.md. Rows 1,2,3,4,26,27,37.
1. Set model, tools and MCP servers before the first message. Switching either mid-chat restarts the cache; for cheap work open a new session or hand it to a subagent.
2. Add text at the end of the chat, never edit the top (rules, CLAUDE.md, tool list). Any hook that injects text must append.
3. Cache goes cold after a pause. UNVERIFIED: ~1 h on a subscription, ~5 min on the API; measure before relying on it. Back after a long pause = full re-read, so hand off and start fresh if the chat is large.
4. Name the file or function ("bug is in checkout.js") so one read is enough.
5. New task: `/clear` (or new chat). After 2 failed corrections: `/rewind` or clear, because failed attempts in context hurt more than unrelated text.
6. Effort: medium by default; high only for hard design or debugging.
7. Judge by money, not tokens: cached input is much cheaper than fresh (UNVERIFIED ratio ~1/20; read real numbers from `tz status`).
8. Switch off unused MCP servers per project; their tool definitions ride on every message.
How to test: ask "how do I switch to a cheaper model now?" in a long chat; the answer must say new session or subagent, not an in-chat switch.
Chat suggestion (when it cannot be automated): "Chat is large or cold: say 'handoff', then start a fresh chat."
- /btw side questions are not added to the main chat, so they do not grow the context the cache re-sends; use them for quick asks.
- Prompt-cache safety audit of hooks: a hook is safe if its injected text is identical every turn or only appended at the end; unsafe if it changes early prompt text, tool lists or the model mid-chat (breaks the cache for everything after).
