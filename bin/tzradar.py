#!/usr/bin/env python3
"""TZ radar: report new releases, commits and licence changes for catalog/radar-watch.json. Reports only: never installs or updates anything.
Usage: tzradar.py [--list FILE] [--state FILE]   Free (gh api). Weekly run is optional and OFF by default (schedule it yourself).
Test hook: TZ_GH=<command> replaces `gh`."""
import json, os, subprocess, sys
PERMISSIVE = {'MIT', 'APACHE-2.0', 'BSD-2-CLAUSE', 'BSD-3-CLAUSE', 'ZLIB', 'ISC'}
here = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]
arg = lambda k, d: a[a.index(k) + 1] if k in a else d
lst = arg('--list', os.path.join(here, '..', 'catalog', 'radar-watch.json'))
stf = arg('--state', os.path.expanduser('~/.claude/token-zombie/radar-state.json'))
gh = os.environ.get('TZ_GH', 'gh').split()

def api(path):
    p = subprocess.run(gh + ['api', path], capture_output=True, text=True, timeout=30)
    return json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip() else None

state = json.load(open(stf)) if os.path.exists(stf) else {}
out = []
for w in json.load(open(lst)):
    r = w['repo']; meta = api('repos/' + r)
    if not meta: out.append('%s: could not read (offline or no access)' % r); continue
    old = state.get(r, {}); rel = api('repos/%s/releases/latest' % r)
    new = {'pushed_at': meta.get('pushed_at'), 'tag': (rel or {}).get('tag_name'), 'licence': (meta.get('license') or {}).get('spdx_id') or 'none'}
    if old:
        if new['tag'] and new['tag'] != old.get('tag'):
            body = ((rel or {}).get('body') or '').lower(); hit = [k for k in w.get('keywords', []) if k in body]
            out.append('%s: new release %s%s' % (r, new['tag'], ' (mentions: %s)' % ', '.join(hit) if hit else ''))
        elif new['pushed_at'] != old.get('pushed_at'): out.append('%s: new commits (pushed %s)' % (r, new['pushed_at']))
        if new['licence'] != old.get('licence'):
            bad = new['licence'].upper() not in PERMISSIVE
            out.append('%s: LICENCE CHANGED %s -> %s%s' % (r, old.get('licence'), new['licence'], '  STOP USING/COPYING: not permissive' if bad else ''))
    else: out.append('%s: first seen (tag %s, licence %s)' % (r, new['tag'], new['licence']))
    state[r] = new
os.makedirs(os.path.dirname(stf), exist_ok=True); json.dump(state, open(stf, 'w'), indent=1)
print('\n'.join(out) or 'radar: no changes')
