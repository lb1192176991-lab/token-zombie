#!/usr/bin/env python3
"""Registry for optional open-source adapters (catalog/oss-registry.json). All OFF by default; stdlib, no network.
Usage: tzoss.py status | on NAME | off NAME | run NAME [ARGS...]   (run refused unless NAME is on)
State: $TZ_STATE or ~/.claude/token-zombie/oss.json. Only one trimmer (caveman|ponytail|llmlingua) may be on."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(os.path.dirname(HERE), 'catalog', 'oss-registry.json')
TRIMMERS = ('caveman', 'ponytail', 'llmlingua')


def _state_path():
    d = os.environ.get('TZ_STATE') or os.path.expanduser('~/.claude/token-zombie')
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, 'oss.json')


def _load():
    try:
        return json.load(open(_state_path(), encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def _on(st, t):
    return st.get(t['name'], t.get('default') == 'on')


def main(argv=None):
    a = sys.argv[1:] if argv is None else list(argv)
    tools = {t['name']: t for t in json.load(open(REG, encoding='utf-8'))['tools']}
    st = _load()
    cmd = a[0] if a else 'status'
    if cmd == 'status':
        for n, t in tools.items():
            print(f"{n:11} {'ON ' if _on(st, t) else 'off'} {t['licence']:15} {t['group']:12} {t['note']}")
        return 0
    if cmd in ('on', 'off', 'run') and len(a) >= 2 and a[1] in tools:
        n = a[1]
        if cmd == 'run':
            if not _on(st, tools[n]):
                print(f"{n} is off. Enable with: tz oss on {n}", file=sys.stderr)
                return 2
            return subprocess.call([sys.executable, os.path.join(os.path.dirname(HERE), tools[n]['adapter'])] + a[2:])
        if cmd == 'on' and n in TRIMMERS:
            for o in TRIMMERS:
                st.pop(o, None)  # one trimmer at a time
        st[n] = cmd == 'on'
        json.dump(st, open(_state_path(), 'w', encoding='utf-8'))
        print(f"{n}: {cmd}")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
