# Owner rules (brief items 7 and 8) reach every generated brief: start brief, resume note, and the helper itself.
import os, tempfile
from harness import ok, done
import tzbriefrule as br
import tzbrief
import tzhandoff

cwd = tempfile.mkdtemp()
p = tzbrief.start(cwd, 'p5 task')
body = open(p, encoding='utf-8').read()
ok('start brief written', os.path.isfile(p))
ok('start brief has both rules', all(r in body for r in br.RULES))
text, _ = tzhandoff.resume(cwd)
out = br.with_rule(text)
ok('resume output carries both rules', all(out.count(r) == 1 for r in br.RULES))
ok('rules not duplicated', br.with_rule(out) == out)
ok('empty brief gets rules only', br.with_rule('') == '\n'.join(br.RULES) + '\n')
ok('no-paid rule names model calls', any('model calls' in r for r in br.RULES))
done()
