#!/usr/bin/env python3
"""Skill budget audit (research A4). Report only; --apply adds `disable-model-invocation: true` to skills named with --hide.
Usage: tzskillaudit.py [--root DIR] [--cap 1536] [--hide NAME ...] [--apply] [--json]. Off: TZ_FEAT_SKILLAUDIT=0. Stdlib, free."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import argparse, glob, json, os, re, sys

CAP = 1536


def parse(path):
    """-> (frontmatter dict of simple 'k: v' lines, body text). Folded/block scalars are joined."""
    t = open(path, encoding='utf-8', errors='replace').read()
    m = re.match(r'---\s*\n(.*?)\n---\s*\n?(.*)', t, re.S)
    if not m: return {}, t
    fm, key = {}, None
    for ln in m.group(1).split('\n'):
        k = re.match(r'([A-Za-z_-]+):\s*(.*)', ln)
        if k and not ln.startswith(' '):
            key = k.group(1); v = k.group(2).strip()
            fm[key] = '' if v in ('>', '|', '>-', '|-') else v.strip('"\'')
        elif key and ln.strip():
            fm[key] = (fm[key] + ' ' + ln.strip()).strip()
    return fm, m.group(2)


def audit(root, cap=CAP):
    rows = []
    for p in sorted(glob.glob(os.path.join(root, 'skills', '*', 'SKILL.md'))):
        fm, body = parse(p)
        d = fm.get('description', '')
        hidden = fm.get('disable-model-invocation', '').lower() == 'true'
        rows.append({'skill': os.path.basename(os.path.dirname(p)), 'path': p, 'desc_chars': len(d),
                     'over_cap': len(d) > cap, 'hidden': hidden,
                     'loaded_words': 0 if hidden else len(d.split()) + len(fm.get('name', '').split()),
                     'body_tokens_est': len(body) // 4, 'big_body': len(body) // 4 > 5000})
    return rows


def hide(row):
    t = open(row['path'], encoding='utf-8').read()
    if not re.match(r'---\s*\n', t) or row['hidden']: return False
    t = re.sub(r'\A(---\s*\n)', r'\1disable-model-invocation: true\n', t, count=1)
    open(row['path'], 'w', encoding='utf-8').write(t); return True


def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument('--root', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    a.add_argument('--cap', type=int, default=CAP); a.add_argument('--hide', nargs='*', default=[])
    a.add_argument('--apply', action='store_true'); a.add_argument('--json', action='store_true')
    a = a.parse_args(argv)
    if os.environ.get('TZ_FEAT_SKILLAUDIT') == '0': print('skillaudit off (TZ_FEAT_SKILLAUDIT=0)'); return 0
    rows = audit(a.root, a.cap)
    if a.json: print(json.dumps(rows, indent=1)); return 0
    tot = sum(r['loaded_words'] for r in rows)
    print('skills: %d, always-loaded words: %d' % (len(rows), tot))
    for r in sorted(rows, key=lambda r: -r['desc_chars'])[:10]:
        print('  %-28s desc %5d chars%s%s' % (r['skill'], r['desc_chars'], '  OVER CAP' if r['over_cap'] else '', '  big body' if r['big_body'] else ''))
    over = [r for r in rows if r['over_cap']]
    print('over cap (%d): %s' % (a.cap, ', '.join(r['skill'] for r in over) or 'none'))
    if a.hide:
        sel = [r for r in rows if r['skill'] in a.hide]
        if a.apply: print('hidden:', ', '.join(r['skill'] for r in sel if hide(r)) or 'none')
        else: print('would hide (add --apply): ' + ', '.join(r['skill'] for r in sel))
    return 0


if __name__ == '__main__': sys.exit(main())
