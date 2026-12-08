#!/usr/bin/env python3
"""After edits: flag CRLF/LF damage and huge diffs. Usage: tzdiffcheck.py [--repo DIR] [--staged] [--base REF] [--max-total N] [--max-file N]
Exit 0 clean, 1 problem found (one line per problem). Read-only: runs git diff/show only."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import subprocess, sys

def git(repo, *a):
    return subprocess.run(['git', '-C', repo] + list(a), capture_output=True).stdout

def check(repo='.', staged=False, base=None, max_total=800, max_file=400):
    rng = (['--cached'] if staged else []) + ([base] if base else [])
    ns = {}
    for l in git(repo, 'diff', '--numstat', *rng).decode(errors='replace').splitlines():
        p = l.split('\t', 2)
        if len(p) == 3 and p[0] != '-': ns[p[2]] = int(p[0]) + int(p[1])
    ns2 = {}
    for l in git(repo, 'diff', '--numstat', '--ignore-space-at-eol', *rng).decode(errors='replace').splitlines():
        p = l.split('\t', 2)
        if len(p) == 3 and p[0] != '-': ns2[p[2]] = int(p[0]) + int(p[1])
    out = []
    for f, n in ns.items():
        if n >= 20 and ns2.get(f, 0) * 10 <= n:
            out.append('LINE-ENDINGS: %s: %d changed lines but ~%d real (CRLF/LF or trailing-space rewrite); restore the original endings' % (f, n, ns2.get(f, 0)))
        elif n > max_file:
            out.append('HUGE-FILE-DIFF: %s: %d changed lines (limit %d); was the whole file rewritten?' % (f, n, max_file))
    tot = sum(ns.values())
    if tot > max_total: out.append('HUGE-DIFF: %d changed lines in %d files (limit %d)' % (tot, len(ns), max_total))
    return out

def main(a):
    g = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    r = check(g('--repo', '.'), '--staged' in a, g('--base'), int(g('--max-total', 800)), int(g('--max-file', 400)))
    print('\n'.join(r) if r else 'diff ok'); return 1 if r else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
