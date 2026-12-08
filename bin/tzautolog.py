#!/usr/bin/env python3
"""Automation log + once-per-event reminders + per-automation off switch + chat-suggestion text. Stdlib, free, no network.
Usage: tzautolog.py status | on NAME | off NAME | once NAME KEY TEXT [--ttl SEC] | log NAME EVENT [MSG] | suggest KIND [k=v ...]
State dir: $TZ_STATE or ~/.claude/token-zombie (auto.log, auto.json switches, auto-seen.json dedupe). Never raises from the library calls."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, sys, time

# True = read-only, free, reversible, capped: ON by default. False = changes files, installs, spends, sends data or loops: OFF until `on`.
AUTOMATIONS = {
    'cache-nudge': True, 'radar-report': True, 'handoff-reminder': True, 'cost-summary': True, 'deny-rules-hint': True,
    'stale-notes-reminder': True, 'size-warn': True, 'diff-check': True,
    'auto-compact': False, 'auto-update': False, 'auto-commit': False, 'loops': False, 'radar-weekly-run': False,
}
SUGGEST = {  # fallback when a thing cannot be automated: one or two plain lines, with the exact reply to use
    'chat_large': "TZ: this chat is ~{k}k tokens, every step re-sends it. Say 'handoff', then start a fresh chat.",
    'cache_cold': "TZ: cache is cold, the next message re-sends ~{k}k tokens uncached. If the task is done say 'handoff' and start fresh.",
    'cache_warn': "TZ: cache goes cold in ~{min} min. Send a message to keep it warm or expect a ~{k}k re-read.",
    'handoff_due': "TZ: task looks finished. Say 'handoff' so the next chat starts from a short note.",
    'licence_change': "TZ: {repo} changed licence to {lic}. Stop copying it; ask me to rebuild the idea clean-room.",
    'deny_rules': "TZ: secret files (.env, SSH keys) are not blocked from reading. Say 'add deny rules' to see the exact lines to approve.",
    'radar_update': "TZ: {n} watched tools have news. Run: python3 bin/tzradar.py run",
    'diff_problem': "TZ: the last edit changed line endings or is very large. Run: python3 bin/tzdiffcheck.py",
    'cost_high': "TZ: this chat has cost about ${usd}. Say 'cost' for the cached vs uncached split.",
}
CAP_SEEN, CAP_LOG = 500, 1_000_000


def state_dir():
    d = os.environ.get('TZ_STATE') or os.path.expanduser('~/.claude/token-zombie')
    try: os.makedirs(d, exist_ok=True)
    except OSError: pass
    return d


def _load(name):
    try:
        with open(os.path.join(state_dir(), name), encoding='utf-8') as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception: return {}


def _save(name, d):
    try:
        p = os.path.join(state_dir(), name); t = p + '.tmp'
        with open(t, 'w', encoding='utf-8') as f: json.dump(d, f)
        os.replace(t, p)
    except OSError: pass


def enabled(name):
    """Switch file wins; else the registry default; unknown names are OFF (safe)."""
    sw = _load('auto.json')
    if name in sw: return bool(sw[name])
    return AUTOMATIONS.get(name, False)


def set_enabled(name, on):
    sw = _load('auto.json'); sw[name] = bool(on); _save('auto.json', sw)


def log(name, event, msg=''):
    try:
        p = os.path.join(state_dir(), 'auto.log')
        if os.path.exists(p) and os.path.getsize(p) > CAP_LOG:  # cap: keep the newest half
            b = open(p, 'rb').read(); open(p, 'wb').write(b[len(b) // 2:].split(b'\n', 1)[-1])
        with open(p, 'a', encoding='utf-8') as f:
            f.write('%s\t%s\t%s\t%s\n' % (time.strftime('%Y-%m-%dT%H:%M:%S'), name, event, str(msg).replace('\n', ' ')[:300]))
    except OSError: pass


def once(name, key, text, ttl=None):
    """Return text the first time (name,key) is seen while the automation is ON; '' otherwise. Logs every decision that matters."""
    if not enabled(name): return ''
    seen = _load('auto-seen.json'); k = '%s|%s' % (name, key); now = time.time()
    if k in seen and (ttl is None or now - seen[k] < ttl): return ''
    seen[k] = now
    if len(seen) > CAP_SEEN:
        seen = dict(sorted(seen.items(), key=lambda kv: kv[1])[-CAP_SEEN // 2:])
    _save('auto-seen.json', seen); log(name, 'fired', key)
    return text


def suggest(kind, **kw):
    try: return SUGGEST[kind].format(**kw)
    except (KeyError, IndexError): return SUGGEST.get(kind, '')


def main(a):
    c = a[0] if a else 'status'
    if c == 'status':
        for n in sorted(AUTOMATIONS): print('%-22s %s%s' % (n, 'ON ' if enabled(n) else 'off', '' if enabled(n) == AUTOMATIONS[n] else '  (changed by you)'))
    elif c in ('on', 'off') and len(a) == 2:
        if a[1] not in AUTOMATIONS: sys.exit('unknown automation: ' + a[1])
        set_enabled(a[1], c == 'on'); log(a[1], c, 'by user'); print('%s: %s' % (a[1], c))
    elif c == 'once' and len(a) >= 4:
        ttl = int(a[a.index('--ttl') + 1]) if '--ttl' in a else None
        t = once(a[1], a[2], a[3], ttl)
        if t: print(t)
    elif c == 'log' and len(a) >= 3: log(a[1], a[2], ' '.join(a[3:]))
    elif c == 'suggest' and len(a) >= 2:
        print(suggest(a[1], **dict(x.split('=', 1) for x in a[2:] if '=' in x)))
    else: sys.exit(__doc__)


if __name__ == '__main__': main(sys.argv[1:])
