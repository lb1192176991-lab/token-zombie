#!/usr/bin/env python3
"""`tz buildflow`: record the build plan: parts, which run in parallel, ONE final test command. Stdlib only.
Rule: build everything first (syntax check only), test once at the end, split big work into parallel sessions (no two writers on the same files).
  tz buildflow rule
  tz buildflow plan --test CMD --part "name:file,file[:after=name]" ...   write handoffs/buildflow.json (refuses overlapping files)
  tz buildflow show                    parts, parallel groups, test command
  tz buildflow done NAME               mark a part built (syntax-checked only)
  tz buildflow test                    print the single test command once all parts are done"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, sys

RULE = ('Build flow: build all parts first and check syntax only (py_compile / node --check); run the tests ONCE at the end with the one recorded '
        'command. Split big work into parallel sessions; no two writers on the same file. `tz buildflow plan` records parts, parallel groups, the test command.')


def _path(cwd='.'):
    return os.path.join(cwd, 'handoffs', 'buildflow.json')


def load(cwd='.'):
    try:
        return json.load(open(_path(cwd), encoding='utf-8'))
    except Exception:
        return None


def groups(parts):
    """Waves of parts that can run in parallel: a part waits for its `after` parts."""
    left, done, out = {p['name']: p for p in parts}, set(), []
    while left:
        wave = [n for n, p in left.items() if set(p.get('after', [])) <= done]
        if not wave:
            raise ValueError('cycle in after=: ' + ', '.join(left))
        out.append(wave); done |= set(wave)
        for n in wave:
            del left[n]
    return out


def plan(test, specs, cwd='.'):
    parts = []
    for s in specs:
        bits = s.split(':')
        if len(bits) < 2 or not bits[0]:
            raise ValueError('part needs name:files, got ' + s)
        after = [a for b in bits[2:] if b.startswith('after=') for a in b[6:].split(',') if a]
        parts.append({'name': bits[0], 'files': [f for f in bits[1].split(',') if f], 'after': after, 'built': False})
    for i, p in enumerate(parts):
        for q in parts[:i]:
            both = set(p['files']) & set(q['files'])
            if both and q['name'] not in p['after'] and p['name'] not in q['after']:
                raise ValueError('%s and %s both write %s without after=: no two writers on one file' % (q['name'], p['name'], sorted(both)[0]))
    groups(parts)
    os.makedirs(os.path.dirname(_path(cwd)), exist_ok=True)
    json.dump({'test': test, 'parts': parts}, open(_path(cwd), 'w', encoding='utf-8'), indent=1)
    return parts


def main(argv):
    c = argv[0] if argv else 'show'
    if c == 'rule':
        print(RULE); return 0
    if c == 'plan':
        test = next((argv[i + 1] for i, a in enumerate(argv) if a == '--test' and i + 1 < len(argv)), '')
        specs = [argv[i + 1] for i, a in enumerate(argv) if a == '--part' and i + 1 < len(argv)]
        if not test or not specs:
            print('usage: tz buildflow plan --test CMD --part "name:file,file[:after=other]" ...', file=sys.stderr); return 2
        try:
            plan(test, specs)
        except ValueError as e:
            print('refused:', e, file=sys.stderr); return 1
        c = 'show'
    d = load()
    if not d:
        print('no plan: tz buildflow plan --test CMD --part ...'); return 1
    if c == 'show':
        for i, w in enumerate(groups(d['parts']), 1):
            print('group %d (parallel): %s' % (i, ', '.join(w)))
        print('built: %s\nONE test at the end: %s' % (', '.join(p['name'] for p in d['parts'] if p['built']) or 'none', d['test']))
    elif c == 'done' and len(argv) > 1:
        for p in d['parts']:
            if p['name'] == argv[1]:
                p['built'] = True
        json.dump(d, open(_path(), 'w', encoding='utf-8'), indent=1); print('marked', argv[1])
    elif c == 'test':
        open_ = [p['name'] for p in d['parts'] if not p['built']]
        print('not built yet: ' + ', '.join(open_) if open_ else d['test'])
        return 1 if open_ else 0
    else:
        print(__doc__); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
