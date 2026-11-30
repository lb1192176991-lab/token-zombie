#!/bin/bash
# tzupdate must never leave downloaded clones behind (2026-11-30: 2,685 tzupd- folders filled a disk). No network.
Z="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"
TZ_UPDATE_BG=1 TMPDIR="$T" TZ_HOME="$T/home" HOME="$T/home" PYTHONPATH="$Z/bin" python3 - <<'PY'
import os, subprocess, sys, tempfile, time, tzupdate as u
tempfile.tempdir = None
fails = []
def ok(n, c):
    if not c: fails.append(n); print('FAIL:', n)
left = lambda: [x for x in os.listdir(tempfile.gettempdir()) if x.startswith('tzupd-')]
real = subprocess.run
class R:
    def __init__(s, rc, out=''): s.returncode, s.stdout = rc, out
def fake(rc):
    def run(cmd, **kw):
        if 'ls-remote' in cmd: return R(0, 'x\trefs/tags/v9.9.9\n')
        if rc is None: raise subprocess.TimeoutExpired(cmd, 90)
        return R(rc)
    return run
e = {'name': 'a', 'repo': 'https://github.com/o/a', 'version': '1.0.0'}
for rc, name in ((1, 'failed clone'), (None, 'timed-out clone')):
    subprocess.run = fake(rc); ok(name + ' leaves nothing', u.up_real(e) is None and not left())
subprocess.run = fake(0); up = u.up_real(e); ok('good clone returns its folder', up and os.path.isdir(up['dir'])); u._drop(up); ok('drop removes it', not left())
u.load = lambda root=None: {'tools': [dict(e, name=n) for n in 'abc']}
u.save = lambda *a, **k: None
u.decide = lambda e, up: ('skip', [])
u.check(force=True); ok('check leaves no clone', not left())
subprocess.run = real
old = tempfile.mkdtemp(prefix='tzupd-'); os.utime(old, (1, 1)); new = tempfile.mkdtemp(prefix='tzupd-'); u._sweep(time.time())
ok('sweep removes old, keeps fresh', not os.path.exists(old) and os.path.exists(new))
keep = tempfile.mkdtemp(prefix='other-'); u._drop({'dir': keep}); ok('never drops other folders', os.path.exists(keep))
u._put({}); started = []; u.subprocess.Popen = lambda *a, **k: started.append(1)
u.start_job(); u.start_job(); ok('unfinished job is not restarted by the next session', len(started) == 1)
print(f'update-clean: pass {8 - len(fails)} fail {len(fails)}'); sys.exit(bool(fails))
PY
r=$?; rm -rf "$T"; exit $r
