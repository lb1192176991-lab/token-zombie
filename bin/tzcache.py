#!/usr/bin/env python3
"""Prompt-cache timer: time left before the newest chat's cache goes cold, and the extra cost if it does.
Usage: tzcache.py [transcript.jsonl] [--nudge | --hook]  (default: newest transcript under ~/.claude/projects)
  --nudge: print ONE line only when cache has <5 min left or is cold on a big chat, once per event (tzautolog 'cache-nudge'); else nothing.
  --hook : same, as UserPromptSubmit additionalContext JSON (not wired into hooks/ yet; the integrator does that).
TTL measured 2026-12-06 on this account: warm up to ~60 min idle (see handoffs/BUILD-RESULTS-2026-12-06.md)."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import glob, json, os, sys, datetime as D
TTL = 3600  # shortcut: fixed 60 min; API-key users get 5 min, set TZ_CACHE_TTL
TTL = int(os.environ.get('TZ_CACHE_TTL', TTL))
BIG = 50_000  # cold nudge only above this many tokens; a small chat costs nothing to restart


def read(f):
    last = ctx = None
    for l in open(f, errors='ignore', encoding='utf-8'):
        try: d = json.loads(l)
        except ValueError: continue
        m = d.get('message')
        if isinstance(m, dict) and m.get('usage') and not d.get('isSidechain'):
            u = m['usage']; last = D.datetime.fromisoformat(d['timestamp'].replace('Z', '+00:00'))
            ctx = u.get('cache_read_input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('input_tokens', 0)
    return last, ctx


def left_seconds(last, now=None):
    return TTL - ((now or D.datetime.now(D.timezone.utc)) - last).total_seconds()


def status(left, ctx):
    if left > 0:
        return 'cache WARM: %d min left%s' % (left // 60, '  (warn: under 5 min, send something or expect a cold restart)' if left < 300 else '')
    return 'cache COLD: next message re-sends ~%dk tokens uncached (cache write is 1.25x base input price)' % (ctx // 1000)


def nudge(f, last, ctx, left):
    """One line or ''. Deduped per transcript+state+last-message so it fires once per event."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tzautolog as A
    if 0 < left < 300:
        txt, st = A.suggest('cache_warn', min=int(left // 60) + 1, k=ctx // 1000), 'warn'
    elif left <= 0 and ctx >= BIG:
        txt, st = A.suggest('cache_cold', k=ctx // 1000), 'cold'
    else:
        return ''
    return A.once('cache-nudge', '%s|%s|%s' % (os.path.basename(f), st, last.isoformat()), txt)


def statusline(raw, now=None):
    """Status-line stdin JSON -> one line from Claude Code's own prompt_cache field (docs: warm, ttl, expires_at, recache_tokens_if_cold; UNVERIFIED names).
    Returns '' if the field is missing, so a bar can fall back to the transcript estimate."""
    try:
        c = json.loads(raw).get('prompt_cache') or {}
        exp = c.get('expires_at'); now = now or D.datetime.now(D.timezone.utc)
        if isinstance(exp, (int, float)): exp = D.datetime.fromtimestamp(exp / 1000 if exp > 1e11 else exp, D.timezone.utc)
        elif isinstance(exp, str): exp = D.datetime.fromisoformat(exp.replace('Z', '+00:00'))
        else: exp = None
        left = (exp - now).total_seconds() if exp else (c.get('ttl') if c.get('warm') else 0)
        if left and left > 0: return 'cache warm %d min' % (left // 60)
        if c.get('warm') is None and exp is None: return ''
        return 'cache cold: ~%dk tokens re-sent' % ((c.get('recache_tokens_if_cold') or 0) // 1000)
    except Exception: return ''


def main(a):
    if '--statusline' in a: print(statusline(sys.stdin.read())); return
    args = [x for x in a if not x.startswith('--')]
    f = args[0] if args else max(glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')), key=os.path.getmtime)
    last, ctx = read(f)
    if not last: sys.exit('no usage found')
    left = left_seconds(last)
    if '--nudge' in a or '--hook' in a:
        try: t = nudge(f, last, ctx, left)
        except Exception: t = ''  # a nudge must never break a hook
        if t and '--hook' in a: print(json.dumps({'hookSpecificOutput': {'hookEventName': 'UserPromptSubmit', 'additionalContext': t}}))
        elif t: print(t)
        return
    print(status(left, ctx))


if __name__ == '__main__': main(sys.argv[1:])
