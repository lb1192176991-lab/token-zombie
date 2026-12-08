# tzremember: remember/recall over tzmemsearch, scoped to one project, secrets redacted, notes replaced by key.
import os, tempfile
from harness import ok, done
import tzremember as r

root = tempfile.mkdtemp()
other = tempfile.mkdtemp()
a = r.remember('deploy rule', 'Deploy only from main, after the Windows CI passes.', ['ci'], root=root)
ok('remember writes note', a['ok'] and os.path.isfile(a['path']))
r.remember('db pass', 'token ' + 'gh' + 'p_abcdefghijklmnopqrstuvwxyz123456 is the db key', root=root)
ok('secret redacted', 'ghp_' not in open(os.path.join(root, 'handoffs', 'memory', 'db-pass.md')).read())
r.remember('deploy rule', 'Deploy from main only after CI passes and the owner OKs.', root=root)
hits = r.recall('deploy main', k=5, root=root)
ok('recall finds note', hits and hits[0]['source'].endswith('deploy-rule.md'))
ok('replace by key keeps one note', sum(1 for h in hits if 'deploy-rule' in h['source']) == 1)
ok('other project sees nothing', r.recall('deploy main', root=other) == [])
ok('empty key refused', r.remember('!!', 'x', root=root)['ok'] is False)
ok('empty text refused', r.remember('k', '   ', root=root)['ok'] is False)
# single store: handoff facts and captures write here; old MASTER.md / capture / solutions files stay readable
import json, subprocess, sys, tzhandoff
leg = tempfile.mkdtemp(); os.makedirs(os.path.join(leg, 'handoffs', 'capture')); os.makedirs(os.path.join(leg, 'docs', 'solutions'))
open(os.path.join(leg, 'handoffs', 'MASTER.md'), 'w').write('# m\n- 2026-01-01 staging deploys need the vpn\n')
open(os.path.join(leg, 'handoffs', 'capture', 'old.md'), 'w').write('# Capture old\n- asked about flaky websocket test\n')
open(os.path.join(leg, 'docs', 'solutions', 'pool.md'), 'w').write('---\ntitle: pool exhaustion\n---\nraise the sqlite pool size\n')
ok('handoff fact goes to the store', tzhandoff.remember(leg, 'lint with ruff only') and os.listdir(os.path.join(leg, 'handoffs', 'memory')))
ok('fact dedupe new store', tzhandoff.remember(leg, 'lint with ruff only') is False)
ok('fact dedupe old store', tzhandoff.remember(leg, 'staging deploys need the vpn') is False)
ok('MASTER.md not written', 'ruff' not in open(os.path.join(leg, 'handoffs', 'MASTER.md')).read())
mt = tzhandoff.memory_tail(leg, 5)
ok('memory_tail: old then new', len(mt) == 2 and 'vpn' in mt[0] and 'ruff' in mt[1])
src = lambda q: [os.path.basename(h['source']) for h in r.recall(q, 5, root=leg)]
ok('recall reads old MASTER.md', 'MASTER.md' in src('staging vpn'))
ok('recall reads old capture', 'old.md' in src('flaky websocket'))
ok('recall reads compound learnings', 'pool.md' in src('sqlite pool'))
tr = os.path.join(leg, 's1234567890abcdef.jsonl')
open(tr, 'w').write(json.dumps({'type': 'user', 'message': {'content': 'please fix the parser'}}) + '\n')
o = subprocess.run([sys.executable, os.path.join(os.path.dirname(r.__file__), 'tzcapture.py'), tr], cwd=leg, capture_output=True, text=True)
ok('tz do remember writes into the store', o.returncode == 0 and os.path.isfile(os.path.join(leg, 'handoffs', 'memory', 'capture-s1234567890a.md')))
ok('capture found by recall', any('capture-' in x for x in src('parser fix')))
done()
