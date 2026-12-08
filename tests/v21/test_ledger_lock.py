# ledger --sync hash: covers git-tracked repo files only, so a clean checkout (any OS) is not falsely STALE.
import os, subprocess, sys, tempfile
from harness import ok, done, Z
sys.path.insert(0, os.path.join(Z, 'bin'))
import tzledger as L

R = tempfile.mkdtemp()
g = lambda *a: subprocess.run(['git', '-C', R, *a], capture_output=True)
g('init', '-q'); g('config', 'user.email', 't@t'); g('config', 'user.name', 't'); g('config', 'core.autocrlf', 'false')
os.makedirs(os.path.join(R, 'docs'))
open(os.path.join(R, 'docs', 'a.md'), 'w', encoding='utf-8').write('proof\n')
g('add', '-A'); g('commit', '-qm', 'i')
L.ROOT = R
it = {'id': 'X', 'check': [{'t': 'file', 'p': 'docs'}]}
h1 = L.item_hash(it, L._tracked())
ok('tracked file is hashed', h1 != '')
open(os.path.join(R, 'docs', 'local-notes.md'), 'w', encoding='utf-8').write('untracked session note\n')
ok('untracked local file does not change the hash', L.item_hash(it, L._tracked()) == h1)
ok('without filtering the untracked file would change it (the old bug)', L.item_hash(it) != h1)
open(os.path.join(R, 'docs', 'a.md'), 'w', encoding='utf-8', newline='').write('proof\r\n')
ok('CRLF copy of a tracked file hashes the same (read() maps CRLF to LF)', L.item_hash(it, L._tracked()) == h1)
open(os.path.join(R, 'docs', 'a.md'), 'w', encoding='utf-8').write('changed proof\n')
ok('changed tracked file still goes STALE', L.item_hash(it, L._tracked()) != h1)
L.ROOT = tempfile.mkdtemp()  # outside any git repo
ok('no git: no filter (None), nothing crashes', L._tracked() is None)
done()
