#!/usr/bin/env python3
"""tz do mutate FILE --test "CMD": plant one small bug in FILE, run CMD, expect it to FAIL, then restore FILE.
A test that still passes with a bug planted does not protect that line. Tries up to --max (default 5) edits.
Works on a temp copy of the file's content; the original is always restored (also on Ctrl-C). Python/JS/shell-style operators only."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import subprocess, sys

SWAPS = [('==', '!='), ('!=', '=='), ('<=', '>'), ('>=', '<'), (' < ', ' > '), (' > ', ' < '), (' and ', ' or '), (' or ', ' and '),
         (' + ', ' - '), (' - ', ' + '), ('True', 'False'), ('False', 'True'), ('true', 'false'), ('false', 'true'), ('&&', '||'), ('||', '&&')]


def candidates(text):
    out, doc = [], False
    for n, line in enumerate(text.split('\n')):
        if line.count('"""') % 2:
            doc = not doc
            continue
        s = line.strip()
        if doc or not s or s.startswith(('#', '//', '*', '"""')):
            continue
        for a, b in SWAPS:
            if a in line:
                out.append((n, a, b))
    return out


def main(argv):
    if not argv or '--test' not in argv:
        print('usage: tz do mutate FILE --test "CMD" [--max N]', file=sys.stderr)
        return 2
    f, cmd = argv[0], argv[argv.index('--test') + 1]
    mx = int(argv[argv.index('--max') + 1]) if '--max' in argv else 5
    orig = open(f, encoding='utf-8').read()
    if subprocess.run(cmd, shell=True, capture_output=True).returncode:
        print('NOT RUN: the test already fails without any change')
        return 2
    cands = candidates(orig)
    step = max(1, len(cands) // mx)
    picks = cands[::step][:mx]
    caught = 0
    try:
        for n, a, b in picks:
            lines = orig.split('\n')
            lines[n] = lines[n].replace(a, b, 1)
            open(f, 'w', encoding='utf-8').write('\n'.join(lines))
            r = subprocess.run(cmd, shell=True, capture_output=True)
            hit = r.returncode != 0
            caught += hit
            print(f"line {n + 1}: '{a.strip()}' -> '{b.strip()}': {'caught' if hit else 'MISSED (test still passes)'}")
    finally:
        open(f, 'w', encoding='utf-8').write(orig)
    print(f"{caught}/{len(picks)} planted bugs caught; file restored")
    return 0 if picks and caught == len(picks) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
