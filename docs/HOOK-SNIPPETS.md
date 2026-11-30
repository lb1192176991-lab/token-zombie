# Hook snippets (for the session that owns hooks/)

## Web research filter (optional, not applied)
Goal: nudge Claude to use `tz web fetch` instead of raw WebFetch. Add to PreToolUse in hooks/hooks.json, matcher `WebFetch`, command hook that prints this additionalContext (advice, not a block):

```json
{"matcher": "WebFetch", "hooks": [{"type": "command", "command": "python3 ${CLAUDE_PLUGIN_ROOT}/bin/tz-guard.py"}]}
```
and in the guard output for tool_name WebFetch: `TOKEN ZOMBIE: for page lookups run: tz web fetch URL --q "question" (keeps only relevant passages, 15 min cache).`
