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
done()
