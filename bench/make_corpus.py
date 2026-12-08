#!/usr/bin/env python3
"""Deterministic public corpus for the TZ benchmark: the same files on every machine, no network, no model.
Seeded synthetic build/test logs (generator from rust/bench/make_inputs.py on branch exp/rust-b2) + outputs of fixed
commands + big source files for the Read path, taken from a pinned commit. Usage: make_corpus.py OUT_DIR"""
import os, random, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN = '96a509f3ba0225afe36139a163d3ebe8ef94a17c'  # pinned repo state for git-derived fixtures

PIECES = [
    'tests/test_x.py::test_a PASSED [ 10%]', 'tests/test_x.py::test_b FAILED [ 20%]',
    'tests/test_y.py::test_c ERROR', 'test_one ... ok', 'test_two ... FAILED', '.s.F..x  [ 40%]',
    'E   AssertionError: expected 3 got 4', 'Traceback (most recent call last):',
    '  File "/' 'Users/u/proj/lib/python3.12/site-packages/pkg/mod.py", line 42, in run',
    '    return handler(req)', '  File "/' 'home/x/app/main.py", line 7, in <module>', '    main()',
    'ValueError: bad input 0x7f3a2b1c', 'During handling of the above exception, another occurred:',
    'npm ERR! code ELIFECYCLE', 'npm WARN deprecated left-pad@1.0.0: use other', 'warning: unused variable: `x`',
    '   Compiling foo v0.1.0 (/a/b/foo)', '    Finished `release` profile [optimized] target(s) in 1.2s',
    'test result: FAILED. 1 passed; 2 failed', 'failures:', '---- tests::it_fails stdout ----',
    ' PASS  src/a.test.js', ' FAIL  src/b.test.js', '  ● suite › case', 'Test Suites: 1 failed, 2 passed, 3 total',
    'panic: runtime error: index out of range', 'goroutine 1 [running]:', 'main.main()', '\tmain.go:12 +0x1d',
    'gcc -Wall -Werror -o a a.c', 'clang: error: linker command failed', 'make: *** [Makefile:3: all] Error 2',
    '\x1b[31mred text\x1b[0m', 'progress 10%\rprogress 50%\rprogress 100%', 'INFO starting server on 8080',
    'DEBUG cache miss key=abc123', 'WARN disk 91% full', 'WARNING: deprecated flag --old', 'ERROR connection refused',
    'Caused by: java.io.IOException: boom', '\tat java.base/java.lang.Thread.run(Thread.java:834)',
    'at node:internal/process/task_queues:95:5', 'at handler (/app/node_modules/express/lib/router.js:12:3)',
    '    at Object.<anonymous> (/src/x.js:3:9)', 'Error: ENOENT: no such file or directory, open /tmp/x',
    'fatal: not a git repository', 'segmentation fault (core dumped)', '✕ should work', '✓ passes', '● spec › fails',
    'Total: 12  Passed: 10', '=== short test summary info ===', '============ FAILURES ============',
    '=== 3 passed, 1 failed in 0.4s ===', 'some plain output line', 'value=42 count=17 id=99', '',
    'Exit code: 1', 'clang++ -c -O2 -Wno-error=unused x.cc', 'rustc --edition 2021 --crate-type lib -D warnings',
]
NOISE = [
    'tests/test_x.py::test_a PASSED [ 10%]', 'test_one ... ok', '   Compiling foo v0.1.0 (/a/b/foo)',
    'INFO starting server on 8080', 'DEBUG cache miss key=abc', 'some plain output line', 'value=42 count=17 id=99',
    '  File "/' 'Users/u/proj/lib/python3.12/site-packages/pkg/mod.py", line 42, in run', '    return handler(req)',
    'at handler (/app/node_modules/express/lib/router.js:12:3)', '\tat java.base/java.lang.Thread.run(Thread.java:834)',
    'WARN disk 91% full', 'warning: unused variable: `x`', 'npm WARN deprecated left-pad@1.0.0', ' PASS  src/a.test.js',
    '✓ passes', '', 'Exit code: 0', '=== 3 passed in 0.4s ===',
]


def synthetic(seed, n):
    rnd = random.Random(seed)
    lines = []
    while len(lines) < n:
        lines.append(rnd.choice(NOISE) + (f' {rnd.randint(0, 999)}' if rnd.random() < 0.3 else '')
                     if rnd.random() < 0.9 else rnd.choice(PIECES))
    return '\n'.join(lines[:n]) + ('\n' if rnd.random() < 0.5 else '')


def sparse(n):
    rnd = random.Random(n)
    return '\n'.join(rnd.choice(NOISE) if rnd.random() > 0.004 else rnd.choice(PIECES) for _ in range(n)) + '\n'


def run(cmd):
    p = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=120)
    return p.stdout + p.stderr


def main(out):
    os.makedirs(os.path.join(out, 'logs'), exist_ok=True)
    os.makedirs(os.path.join(out, 'reads'), exist_ok=True)
    files = {f'logs/syn_{s:04d}.txt': synthetic(s, 60 + (s * 37) % 700) for s in range(400)}
    files['logs/syn_big_1201.txt'] = synthetic(7001, 1201)
    files['logs/syn_big_10000.txt'] = synthetic(7002, 10000)
    files['logs/sparse_1201.txt'] = sparse(1201)
    files['logs/sparse_10000.txt'] = sparse(10000)
    files['logs/edge_unicode.txt'] = '\n'.join(['ok line %d' % i for i in range(55)] + ['refužed to connect', 'ACCEſ denied',
                                                                                     'K·illed', 'ERROR: ✕ bad', 'error in été']) + '\n'
    files['logs/real_gitlog.txt'] = run(f'git log --stat -n 60 {PIN}')
    files['logs/real_traceback_one.txt'] = run('python3 -c "import json; print(1)\nraise ValueError(\'boom\')"')
    files['logs/real_recursion.txt'] = run('python3 -c "def f(n):\n  return f(n+1)\nf(0)"')
    files['logs/real_shell_mixed.txt'] = run('for i in $(seq 1 80); do echo "test case $i ... ok"; done; echo "test case 81 ... FAILED";'
                                             ' echo "Error: boom"; for i in $(seq 1 60); do echo "warn $i"; done')
    for f in ('bin/tz-guard.py', 'bin/tzcont.py', 'bin/tzcompound.py', 'README.md'):  # Read path: big source files
        files['reads/' + f.replace('/', '__')] = run(f'git show {PIN}:{f}')
    for name, text in files.items():
        with open(os.path.join(out, name), 'w', encoding='utf-8', newline='') as fh:
            fh.write(text)
    return len(files)


if __name__ == '__main__':
    print(main(sys.argv[1]) if len(sys.argv) == 2 else 'usage: make_corpus.py OUT_DIR')
