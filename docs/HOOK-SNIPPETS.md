# Hook snippets (for the session that owns hooks/)

## Web research filter (optional, not applied)
Goal: nudge Claude to use `tz web fetch` instead of raw WebFetch. Add to PreToolUse in hooks/hooks.json, matcher `WebFetch`, command hook that prints this additionalContext (advice, not a block):

```json
{"matcher": "WebFetch", "hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/bin/tzpy\" \"${CLAUDE_PLUGIN_ROOT}/bin/tz-guard.py\""}]}
```
and in the guard output for tool_name WebFetch: `TOKEN ZOMBIE: for page lookups run: tz web fetch URL --q "question" (keeps only relevant passages, 15 min cache).`
# Hook snippets (not applied: hooks/ and bin/tz-start.py / tz-guard.py belong to the build session)
Each snippet is small, fails open, and adds no import to the hot path unless its feature is on. Paste when ready.

## 1. Write-less level at SessionStart (bin/tz-start.py)
Replace the fixed "write less: ..." sentence inside `LEAN` with `tzlevel.text()` (shorten other text if the 4300-char cap is hit):
```python
try:
    import tzlevel; WRITELESS = tzlevel.text()   # lite/normal/strict, stored via tz choice key writeless_level
except Exception:
    WRITELESS = 'write less: no dead code, unused imports or unasked features.'
```
Optional second line for delegation (off by default; ~420 chars): `tzlevel.DELEGATE`.

## 2. hookify-style rules (bin/tz-guard.py, PreToolUse + UserPromptSubmit + Stop)
Only when `.claude/hookify.*.local.md` files exist (glob first, so no cost otherwise):
```python
import glob, os
if glob.glob(os.path.join(cwd, '.claude', 'hookify.*.local.md')):
    import tzhookify
    ev, f = ('bash', {'command': ti.get('command', '')}) if tool == 'Bash' else \
            ('file', {'file_path': ti.get('file_path', ''), 'content': ti.get('content', '') or ti.get('new_string', ''), 'new_text': ti.get('new_string', ''), 'old_text': ti.get('old_string', '')})
    block, msg = tzhookify.evaluate(ev, f, cwd)          # prompt event: ('prompt', {'user_prompt': prompt}); stop: ('stop', {'transcript': text})
    if msg:
        # PreToolUse: block -> {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": msg}}
        #             warn  -> additionalContext = msg
```

## 3. ralph-style loop (Stop hook)
```python
import tzralph
reason = tzralph.decide(last_assistant_text, cwd)       # None when no loop, promise seen, or max reached
if reason:
    print(json.dumps({'decision': 'block', 'reason': reason})); sys.exit(0)
```
Loop starts only by `tz ralph start "PROMPT" --max N [--promise TEXT]`; ask the owner first (tz-loop skill). Always bounded (default max 10).

## 4. release gate before push (PreToolUse on Bash; owner of hooks/ wires it)
Refuse `git push` after v1 unless the gate record passes (the first push is exempt: `tz gate release exempt "first push"`):
```python
import re, subprocess
if tool == 'Bash' and re.search(r'\bgit\s+push\b', ti.get('command', '')):
    r = subprocess.run(['python3', os.path.join(BIN, 'tz'), 'gate', 'release', 'require'], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        # deny: permissionDecision "deny", permissionDecisionReason = r.stderr.strip()
        pass
```

## 5. findway / buildflow rule text
Both rules are already in the lean rules (bin/tz-start.py LEAN). Optional one-liners for a hook: `tz findway rule`, `tz buildflow rule`. On a blocker the hook may append `tz findway ask "TASK" "BLOCKER"` output (one AskUserQuestion line; answered once per key).

## loop guard
PostToolUse hook (all tools; hooks/ owner adds it). Feature 77, `bin/tzloopguard.py`. Adds one instruction line when a loop is detected (same call x4, same error x3, 5 of last 6 calls failing, 10 calls with nothing new, 6 subagents in 10 min); fails open.
```json
{"matcher": "*", "hooks": [{"type": "command", "command": "sh \"${CLAUDE_PLUGIN_ROOT}/bin/tzpy\" \"${CLAUDE_PLUGIN_ROOT}/bin/tz-loopguard-hook.py\""}]}
```
or inline in an existing PostToolUse handler that has the parsed hook JSON `data`:
```python
import tzloopguard
line = tzloopguard.observe(data)        # '' when fine; uses data['session_id']
if line:
    print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext': line}}))
```
A standalone file is not needed if inlined; if wanted, it is those 4 lines after `data = json.load(sys.stdin)` with `sys.path.insert(0, os.path.dirname(__file__))`.

### loop guard: compact retry guard (the main job)
Stops the "/compact interrupted, retried again and again" loop. Max 1 compact job at a time (lock), 30 min cooldown after a failure, after 2 failed or interrupted compacts no 3rd try: it writes the handoff and prints "Compact failed twice, starting fresh session. Handoff: PATH".
```python
import tzloopguard
# 1. wherever a compact is suggested or started (PreCompact hook, tz-autocompact, the compact suggestion): skip it when not allowed
ok, why = tzloopguard.compact_start(sid)         # takes the lock; (False, reason) -> do NOT compact / do NOT suggest
# PreCompact: when not ok, exit 2 with `why` on stderr to block the compact
# 2. PostCompact (and also from a Stop/SessionStart check when a lock is older than 3 min = interrupted compact):
msg = tzloopguard.compact_end(sid, ok=True, before=tokens_before, after=tokens_after, cwd=cwd)   # ok=False for an error or interrupt
if msg: print(json.dumps({'systemMessage': msg}))   # '' normally; one line after a failure; fresh-session line after the 2nd
```
Success (size dropped) resets the counter. CLI for scripts: `tz loopguard compact start|ok|fail [BEFORE AFTER]|status` (`start` exits 1 = do not compact).
