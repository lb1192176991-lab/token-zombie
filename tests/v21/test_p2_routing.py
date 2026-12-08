# Part 2 routing: choose_model, limit fallback, advisor check/apply, subagent mod parity with tzroute.
import os, tempfile
from harness import ok, done, Z
import tzroute, tzfallback, tzadvisor

ok('subagent easy -> haiku', tzroute.choose_model('list all files in src', {'subagent': True})['model'] == 'haiku')
ok('subagent hard -> sonnet', tzroute.choose_model('architect a security migration', {'subagent': True})['model'] == 'sonnet')
ok('main hard -> opus', tzroute.choose_model('implement race condition fix in auth')['model'] == 'opus')
ok('override kept', tzroute.choose_model('x', {'override': 'Sonnet'})['model'] == 'sonnet')

mod = open(os.path.join(Z, 'mods', 'tz-subagent-model', 'hooks', 'register.tsx'), encoding='utf-8').read()
ok('mod EASY parity', f'/{tzroute.EASY_RE}/i' in mod)
ok('mod HARD parity', f'/{tzroute.HARD_RE}/i' in mod)

no_tools = lambda w: None
ok('ok state continues', tzfallback.plan('x', 'ok', 10)['action'] == 'continue')
ok('warn + codex hands off', tzfallback.plan('x', 'warn', 90, which=lambda w: '/bin/' + w if w == 'codex' else None)['worker'] == 'codex')
ok('stop + opencode only', tzfallback.plan('x', 'stop', 100, which=lambda w: w == 'opencode')['worker'] == 'opencode')
p = tzfallback.plan('x', 'warn', 90, which=no_tools)
ok('no tool -> continue with reason', p['action'] == 'continue' and 'no fallback CLI' in p['reason'])

d = tempfile.mkdtemp()
md = os.path.join(d, 'CLAUDE.md')
open(md, 'w').write('# mine\n')
settings = os.path.join(d, 'settings.json')
open(settings, 'w').write('{"model": "sonnet"}')
modf = os.path.join(d, 'register.tsx')
open(modf, 'w').write(mod)
rows = {r[0]: r[1] for r in tzadvisor.check(settings, modf, md)}
ok('check sonnet + mod ok', rows['main model sonnet'] is True and rows['Explore subagents on haiku'] is True)
ok('check block missing', rows['routing rules block'] is False and rows['advisor opus (hard steps)'] is None)
tzadvisor.apply(md, yes=False)
ok('dry run leaves file', '<!-- TZ-MODEL-RULES' not in open(md).read())
tzadvisor.apply(md, yes=True)
txt = open(md).read()
ok('apply writes block and keeps user text', '# mine' in txt and '<!-- TZ-MODEL-RULES -->' in txt)
done()
