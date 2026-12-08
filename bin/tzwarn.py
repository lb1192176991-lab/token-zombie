#!/usr/bin/env python3
"""Cache-cold / idle-resend warnings, one chat line each, once per event. Stdlib, free, no network, never raises.
Library: warn(payload) -> str|None. payload = statusline/hook JSON (dict or str) with optional prompt_cache{warm,ttl,expires_at,
recache_tokens_if_cold}, model, session_id, transcript_path, scheduled_tasks/loops. Falls back to the transcript estimate (tzcache).
Switches: TZ_FEAT_CACHE=0 (cache + cost lines), TZ_FEAT_IDLEWARN=0 (idle line); plus tzautolog 'cache-warn' / 'idle-warn'.
Keep-warm pings are NOT built (they cost tokens). CLI: tzwarn.py < payload.json"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import datetime as D, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzautolog as A, tzcache, tzprice

A.AUTOMATIONS.setdefault('cache-warn', True); A.AUTOMATIONS.setdefault('idle-warn', True)  # read-only chat lines: ON


def _off(var): return os.environ.get(var, '1') == '0'


def _cache(p, now):
    """-> (left_seconds|None, tokens_if_cold|None) from prompt_cache, else from the transcript."""
    c = p.get('prompt_cache') or {}
    if isinstance(c, dict) and c:
        exp = c.get('expires_at')
        if isinstance(exp, (int, float)): exp = D.datetime.fromtimestamp(exp / 1000 if exp > 1e11 else exp, D.timezone.utc)
        elif isinstance(exp, str): exp = D.datetime.fromisoformat(exp.replace('Z', '+00:00'))
        else: exp = None
        left = (exp - now).total_seconds() if exp else (c.get('ttl') if c.get('warm') else 0 if c.get('warm') is False else None)
        return left, c.get('recache_tokens_if_cold'), (exp.isoformat() if exp else '')
    f = p.get('transcript_path')
    if f and os.path.exists(f):
        last, ctx = tzcache.read(f)
        if last: return tzcache.left_seconds(last, now), ctx, last.isoformat()
    return None, None, ''


def cold_cost(model, tokens):
    """EST usd to re-write `tokens` into a cold cache (1h write price); None if unknown. EST list price, not billing."""
    if not tokens: return None
    return tokens * tzprice.price(model)[0] * tzprice.CACHE['write_1h'] / 1e6


def _active(p):
    return any(p.get(k) for k in ('scheduled_tasks', 'loops', 'cron', 'scheduled')) or A.enabled('loops')


def warn(payload, now=None):
    try:
        p = json.loads(payload) if isinstance(payload, (str, bytes)) else (payload or {})
        now = now or D.datetime.now(D.timezone.utc); sid = str(p.get('session_id') or 'x'); out = []
        if not _off('TZ_FEAT_CACHE'):
            left, tok, ev = _cache(p, now)
            if left is not None and tok and (left <= 0 and tok >= tzcache.BIG or 0 < left < 300):
                st = 'warn' if left > 0 else 'cold'
                usd = cold_cost(p.get('model') if isinstance(p.get('model'), str) else (p.get('model') or {}).get('id'), tok)
                cost = ' (~$%.2f EST)' % usd if usd else ''
                txt = ('TZ: cache cold in %d min; switching model costs a full rewrite (~%dk tokens%s). Send a message to keep it warm.' % (int(left // 60) + 1, tok // 1000, cost)
                       if st == 'warn' else
                       'TZ: cache is cold; the next send re-writes ~%dk tokens%s, switching model costs a full rewrite too. A short handoff + fresh chat is cheaper than resuming.' % (tok // 1000, cost))
                out.append(A.once('cache-warn', '%s|%s|%s' % (sid, st, ev), txt))
        if not _off('TZ_FEAT_IDLEWARN') and _active(p):
            out.append(A.once('idle-warn', sid, 'TZ: scheduled tasks/loops are active; each idle check-in re-sends the whole chat. See /usage for idle resends; stop them when done.'))
        return ' '.join(x for x in out if x) or None
    except Exception: return None


if __name__ == '__main__':
    r = warn(sys.stdin.read())
    if r: print(r)
