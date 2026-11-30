#!/usr/bin/env python3
"""Static audit: which of the 69 board features are reachable from a hook entry file (import graph), per checkout. Usage: audit_automation.py [ROOT]
Reachable = some hook entry (tz-guard, tz-start, tz-compact, tz-autocompact) imports the feature's module, directly or through other bin/ modules.
It does NOT prove the feature fires by default (flags, event gating): the table says so."""
import json, os, re, sys
R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..'))
B = os.path.join(R, 'bin')
ENTRY = ['tz-guard.py', 'tz-start.py', 'tz-compact.py', 'tz-autocompact.py']
mods = {f[:-3] for f in os.listdir(B) if f.endswith('.py') and re.match(r'tz\w+\.py$', f)}
def imports(f):
    try:
        s = open(os.path.join(B, f), encoding='utf-8', errors='ignore').read()
    except OSError:
        return set()
    out = set(re.findall(r'^\s*import ([\w, ]+)', s, re.M)) | set(re.findall(r'^\s*from (tz\w+) import', s, re.M))
    names = set()
    for g in out:
        names |= {x.strip() for x in g.split(',')}
    return {n for n in names if n in mods} | {m for m in re.findall(r"['\"](tz[a-z0-9_]+)['\"]", s) if m in mods}
reach, todo = set(), []
for e in ENTRY:
    todo += list(imports(e))
while todo:
    m = todo.pop()
    if m in reach:
        continue
    reach.add(m); todo += list(imports(m + '.py'))
# command -> module from bin/tz dispatch tables
tzs = open(os.path.join(B, 'tz'), encoding='utf-8').read()
cmd2mod = dict(re.findall(r"'([\w-]+)': '(tz\w+)'", tzs))
rows = json.load(open(os.path.join(B, 'tzfeatures.json')))
for r in rows:
    c = re.sub(r'[*\s].*', '', r[4]).strip()
    m = cmd2mod.get(c) or ('tz' + c.replace('-', '') if ('tz' + c.replace('-', '')) in mods else None)
    if not m and re.search(r"c == '%s'[^\n]*\n\s*import (tz\w+)" % re.escape(c), tzs):
        m = re.search(r"c == '%s'[^\n]*\n\s*import (tz\w+)" % re.escape(c), tzs).group(1)
    print('\t'.join([r[0], r[2], r[3], c, m or '?', 'AUTO' if m in reach else 'MANUAL']))
