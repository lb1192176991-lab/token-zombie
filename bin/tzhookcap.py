#!/usr/bin/env python3
"""Hook output-risk scan (research A5). Report only. Claude Code caps hook output at 10,000 chars and rejects '../' outside the plugin root (2.1.335+).
Usage: tzhookcap.py [--root DIR] [--json] | tzhookcap.py --stdin   (measure one hook output piped in). Exit 1 if findings. Off: TZ_FEAT_HOOKCAP=0."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import argparse, json, os, re, sys

LIMIT = 10000
ROOT_VAR = re.compile(r'\$\{?CLAUDE_PLUGIN_ROOT\}?/?')


def commands(hooks):
    for ev, groups in (hooks.get('hooks') or {}).items():
        for g in groups:
            for h in g.get('hooks', []):
                if h.get('type', 'command') == 'command' and h.get('command'): yield ev, h['command']


def script_of(cmd, root):
    for m in re.finditer(r'["\']?(\$\{?CLAUDE_PLUGIN_ROOT\}?/[^"\'\s]+)', cmd):
        p = os.path.join(root, ROOT_VAR.sub('', m.group(1), count=1))
        if os.path.isfile(p) and not p.endswith(('tzpy',)): return p
    return None


def outside_root(cmd):
    c = ROOT_VAR.sub('', cmd)
    return bool(re.search(r'(^|[\s"\'/])\.\./', cmd)) and ('..' in c)


def static_risk(path):
    """Heuristic on source: prints/emits but no slice or cap constant <= LIMIT, or a literal > LIMIT chars."""
    try: t = open(path, encoding='utf-8', errors='replace').read()
    except OSError: return None
    big = [len(m) for m in re.findall(r'"""(.*?)"""|\'\'\'(.*?)\'\'\'', t, re.S) for m in m if len(m) > LIMIT]
    emits = re.search(r'\bprint\(|sys\.stdout\.write|console\.log|process\.stdout\.write|\becho\b', t)
    capped = re.search(r'\[:\s*(\d+)\s*\]', t) and any(int(n) <= LIMIT for n in re.findall(r'\[:\s*(\d+)\s*\]', t)) or re.search(r'\b(CAP|LIMIT|MAX)\w*\s*=\s*\d+', t)
    if big: return 'literal of %d chars' % big[0]
    if emits and not capped: return 'prints with no visible cap <= %d' % LIMIT
    return None


def scan(root):
    f = []
    hp = os.path.join(root, 'hooks', 'hooks.json')
    try: hooks = json.load(open(hp, encoding='utf-8'))
    except (OSError, ValueError): return [{'kind': 'error', 'msg': 'cannot read hooks/hooks.json'}]
    for ev, cmd in commands(hooks):
        if outside_root(cmd): f.append({'kind': 'outside-root', 'event': ev, 'cmd': cmd, 'msg': "'../' path in hook command (rejected by Claude Code 2.1.335+)"})
        s = script_of(cmd, root)
        r = static_risk(s) if s else None
        if r: f.append({'kind': 'output-risk', 'event': ev, 'script': os.path.relpath(s, root), 'msg': r})
    return f


def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    a.add_argument('--json', action='store_true'); a.add_argument('--stdin', action='store_true')
    a = a.parse_args(argv)
    if os.environ.get('TZ_FEAT_HOOKCAP') == '0': print('hookcap off (TZ_FEAT_HOOKCAP=0)'); return 0
    if a.stdin:
        n = len(sys.stdin.read()); print('hook output %d chars%s' % (n, ' > %d: will be spilled to a file' % LIMIT if n > LIMIT else ' ok')); return int(n > LIMIT)
    f = scan(a.root)
    if a.json: print(json.dumps(f, indent=1))
    else:
        for x in f: print('%s %s %s: %s' % (x['kind'], x.get('event', ''), x.get('script') or x.get('cmd', ''), x['msg']))
        print('hookcap: %d finding(s)' % len(f))
    return 1 if f else 0


if __name__ == '__main__': sys.exit(main())
