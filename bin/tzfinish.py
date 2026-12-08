#!/usr/bin/env python3
"""tz do finish --test "CMD": build the 'done' message from evidence, refuse if there is none.
Runs CMD (your tests), reads git and the ledger, prints what was checked. Exit 1 on any gap. No model, no network.
Usage: tzfinish.py --test "CMD" | --no-test "reason it cannot run"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'bin')


def sh(cmd, **k):
    return subprocess.run(cmd, shell=isinstance(cmd, str), cwd=ROOT, capture_output=True, text=True, **k)


def main(a):
    gaps, lines = [], []
    if '--test' in a and a.index('--test') + 1 < len(a):
        cmd = a[a.index('--test') + 1]
        r = sh(cmd, timeout=1800)
        tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
        lines.append(f"Tests: `{cmd}` exit {r.returncode}: " + ' | '.join(tail))
        if r.returncode:
            gaps.append('tests failed')
    elif '--no-test' in a and a.index('--no-test') + 1 < len(a):
        lines.append('Tests: NOT RUN: ' + a[a.index('--no-test') + 1])
        gaps.append('tests not run')
    else:
        print('need --test "CMD" or --no-test "reason"', file=sys.stderr)
        return 2
    st = sh('git status --porcelain').stdout.splitlines()
    lines.append(f"Changed files: {len(st)} uncommitted" if st else 'Changed files: none uncommitted')
    led = sh([sys.executable, os.path.join(B, 'tzledger.py')]).stdout.splitlines()
    lines += ['Ledger: ' + l for l in led if l.startswith(('counts:', 'NO/PARTIAL', 'STALE'))]
    if any(l.startswith('NO/PARTIAL EVIDENCE: ') and not l.endswith(' 0') for l in led):
        gaps.append('ledger items without evidence')
    if any(l.startswith('STALE') and not l.split('): ')[1].startswith('0') for l in led):
        gaps.append('stale ledger proofs')
    print('\n'.join(lines))
    print('READY: every check above passed.' if not gaps else 'NOT READY: ' + '; '.join(gaps))
    return 1 if gaps else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
