#!/usr/bin/env python3
"""Hash-chained log helper (research B22), tamper evidence only, no signing. Stdlib.
Line format: `<prev16>|<line>|<hash16>`, hash16 = sha256(prev16+"|"+line)[:16]; first prev = 16 zeros; "|" in text becomes "/".
Library: append(path, line) -> str; verify(path) -> (ok, bad_line_no or None). CLI: append FILE TEXT | verify FILE.
Adopt in tzautolog.py: replace its log-file write with `tzlogchain.append(path, line)` and run `verify` from tz status. Off: TZ_FEAT_LOGCHAIN=0 (append writes plain)."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import hashlib, os, sys

GENESIS = '0' * 16


def _h(prev, line): return hashlib.sha256((prev + '|' + line).encode('utf-8')).hexdigest()[:16]


def _last(path):
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 4096)); tail = f.read().decode('utf-8', 'replace')
    except OSError: return GENESIS
    ls = [l for l in tail.split('\n') if l.strip()]
    return ls[-1].rsplit('|', 1)[-1] if ls and ls[-1].count('|') >= 2 else GENESIS


def append(path, line):
    line = line.replace('\n', ' ').replace('|', '/')
    if os.environ.get('TZ_FEAT_LOGCHAIN') == '0': out = line
    else:
        prev = _last(path); out = '%s|%s|%s' % (prev, line, _h(prev, line))
    with open(path, 'a', encoding='utf-8', newline='') as f: f.write(out + '\n')
    return out


def verify(path):
    prev = GENESIS
    try: lines = [l for l in open(path, encoding='utf-8').read().split('\n') if l.strip()]
    except OSError: return True, None
    for i, l in enumerate(lines, 1):
        p = l.split('|')
        if len(p) != 3 or p[0] != prev or _h(p[0], p[1]) != p[2]: return False, i
        prev = p[2]
    return True, None


def main(argv=None):
    a = argv if argv is not None else sys.argv[1:]
    if len(a) >= 3 and a[0] == 'append': print(append(a[1], ' '.join(a[2:]))); return 0
    if len(a) == 2 and a[0] == 'verify':
        ok, bad = verify(a[1]); print('chain ok' if ok else 'chain BROKEN at line %d' % bad); return 0 if ok else 1
    print(__doc__.split('\n')[0]); return 2


if __name__ == '__main__': sys.exit(main())
