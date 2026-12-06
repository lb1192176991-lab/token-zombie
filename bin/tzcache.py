#!/usr/bin/env python3
"""Prompt-cache timer: time left before the newest chat's cache goes cold, and the extra cost if it does.
Usage: tzcache.py [transcript.jsonl]  (default: newest transcript under ~/.claude/projects)
TTL measured 2026-12-06 on this account: warm up to ~60 min idle (see handoffs/BUILD-RESULTS-2026-12-06.md)."""
import glob, json, os, sys, datetime as D
TTL = 3600  # shortcut: fixed 60 min; API-key users get 5 min, set TZ_CACHE_TTL
TTL = int(os.environ.get('TZ_CACHE_TTL', TTL))
f = sys.argv[1] if len(sys.argv) > 1 else max(glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')), key=os.path.getmtime)
last = ctx = None
for l in open(f, errors='ignore'):
    try: d = json.loads(l)
    except ValueError: continue
    m = d.get('message')
    if isinstance(m, dict) and m.get('usage') and not d.get('isSidechain'):
        u = m['usage']; last = D.datetime.fromisoformat(d['timestamp'].replace('Z', '+00:00'))
        ctx = u.get('cache_read_input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('input_tokens', 0)
if not last: sys.exit('no usage found')
left = TTL - (D.datetime.now(D.timezone.utc) - last).total_seconds()
if left > 0:
    print('cache WARM: %d min left%s' % (left // 60, '  (warn: under 5 min, send something or expect a cold restart)' if left < 300 else ''))
else:
    print('cache COLD: next message re-sends ~%dk tokens uncached (cache write is 1.25x base input price)' % (ctx // 1000))
