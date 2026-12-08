# tzlogc.is_error() keyword gate: a line without any _ERR_KEYS word skips the slow regexes.
# Guard: the gate must never hide a failure the full regex would catch.
import importlib.util, os, re, sys
from harness import ok, done, Z

sys.path.insert(0, os.path.join(Z, 'bin'))
spec = importlib.util.spec_from_file_location('tzlogc_t', os.path.join(Z, 'bin', 'tzlogc.py'))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def slow(line):  # is_error without the gate: the reference
    if m._PY_PROGRESS_FAIL.match(line) and line.strip():
        return True
    if m._PASS.search(line):
        return False
    if m._COMPILER.match(line):
        line = m._FLAG.sub('', line)
    return bool(m._ERR.search(line))


hits = ['AssertionError: x', 'FAILED test_a', 'fatal: no repo', 'CRITICAL disk', 'Exception in thread', 'Traceback (most',
        'panic: nil', 'Permission denied', 'Timed out after 5s', 'timeout', 'segfault at 0', 'Segmentation fault', 'abort()',
        'Killed', 'Connection refused', 'Unhandled rejection', 'undefined reference to foo', 'core dumped', 'not found: x',
        "cannot open", "can't read", 'could not resolve', 'npm ERR! code', 'ENOENT: no such', 'EACCES', 'EPERM', 'EADDRINUSE',
        'ECONNRESET', 'EMFILE', 'not ok 3 - x', '  ✕ adds', '✖ bad', '✗ x', '✘ y', '● Suite', 'E   assert 1', '*** Error',
        'FAIL src/x.test.js', 'Build FAILED.', 'ERROR: x', 'eRrOr mixed case', 'ſtrange erroR', '  E  indented E line']
quiet = ['test_a PASSED', 'Compiling foo v1', 'Downloading x', '  at main (index.js:3:1)', 'hello world', '', '   ', '12 passed',
         'INFO starting', 'tests/test_x.py::test_y PASSED [ 50%]', 'gcc -Werror -c x.c', '✓ works', 'all good here']
miss = [l for l in hits + quiet if m.is_error(l) != slow(l)]
ok('gate agrees with the full regex on %d sample lines: %s' % (len(hits) + len(quiet), miss[:3]), not miss)
ok('known failure lines are still kept', all(m.is_error(l) for l in hits if slow(l)))
# Every literal word in _ERR must be covered by a key, so a future _ERR edit without a key fails here.
alts = m._ERR.pattern.lower().split('|')  # top-level alternatives; drop optional groups and escapes for a literal sample
words = [w for w in (re.sub(r'\(\?:[^)]*\)\?', '', x).replace('\\', '').strip() for x in alts) if re.fullmatch(r"[a-z' !]{3,}", w)]
gap = [w for w in words if not any(k in w for k in m._ERR_KEYS)]
ok('every _ERR word has a gate key: %s' % gap[:5], not gap)
done()
