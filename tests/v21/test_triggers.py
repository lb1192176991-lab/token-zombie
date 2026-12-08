# Automatic triggers (TZ absorb): one free local check per trigger. No model call, no network.
import io, os, sys, tempfile, contextlib, json
H = tempfile.mkdtemp()
os.environ['HOME'] = H
from harness import ok, done, guard, Z
import tztriggers as tt

src = open(os.path.join(Z, 'bin', 'tz-guard.py'), encoding='utf-8').read()
# 1 output compression, 2 duplicate/cache check: already wired in tz-guard.py
ok('1 output trim wired on PostToolUse', 'from tzout import trim' in src)
ok('2 duplicate-call advice + cache nudge wired', 'tzlive.on_event' in src and 'tzcache.nudge' in src)
# 3 easy subagents to haiku: mod is part of the plugin, no command
mod = open(os.path.join(Z, 'mods', 'tz-subagent-model', 'hooks', 'register.tsx'), encoding='utf-8').read()
ok('3 subagent mod sets haiku and is bundled', "model: 'haiku'" in mod and 'tz-subagent-model' in open(os.path.join(Z, '.claude-plugin', 'plugin.json')).read())
# 4 fallback offer near the limit, once per 3 h, off switch
import tzfallback
tzfallback.plan = lambda p, **k: {'action': 'handoff', 'worker': 'codex', 'reason': 'plan limit warn (91%): codex is installed'}
ok('4 fallback offered near limit', 'codex' in tt.fallback({'prompt': 'x'}))
ok('4 fallback once', tt.fallback({'prompt': 'x'}) == '')
# 5 rules in every subagent brief
out, _ = guard({'hook_event_name': 'SubagentStart', 'session_id': 's5'}, home=H)
ctx = (out.get('hookSpecificOutput') or {}).get('additionalContext', '')
ok('5 SubagentStart carries never-cancel + no-paid', 'never cancels' in ctx and 'no paid tests' in ctx)
# 6 memory recall: relevant only, <= 300 chars, once per session
proj = tempfile.mkdtemp()
import tzremember
tzremember.remember('caption timing', 'Caption timing: every cut edge checked against word times before render.', root=proj)
d = {'cwd': proj, 'session_id': 's6', 'prompt': 'fix the caption timing on the render'}
m = tt.memory(d)
ok('6 memory recalled for a relevant prompt', 'word times' in m and len(m) <= 300)
ok('6 memory not repeated in the session', tt.memory(d) == '')
ok('6 no recall for an unrelated prompt', tt.memory({'cwd': proj, 'session_id': 's7', 'prompt': 'deploy the website banner'}) == '')
# 7 setup recommender once per project
os.makedirs(os.path.join(proj, '.git'))
ok('7 setup tips on first open', 'TOKEN ZOMBIE setup' in tt.setup({'cwd': proj}))
ok('7 setup tips only once', tt.setup({'cwd': proj}) == '')
# 8 verify-before-done on Stop
f = os.path.join(proj, 'real.py'); open(f, 'w').write('x')
ok('8 missing claimed file warned', 'file missing' in tt.verify({'last_assistant_message': 'Done: fixed %s and /nope/zz/gone.py.' % f}))
ok('8 existing files pass', tt.verify({'last_assistant_message': 'Done: fixed `%s`.' % f}) == '')
# 9 tz web: cheap snapshot by default
import tzweb
page = os.path.join(proj, 'p.html'); open(page, 'w').write('<h1>Title</h1><a href="/a">Link</a>')
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    tzweb.main([page])
ok('9 tz web URL gives the snap', buf.getvalue().startswith('[tz web snap'))
# 10 advisor once per machine
tt.advisor()
ok('10 advisor only once', tt.advisor() == '')
# 11 model aliases + price family fallback
import tzprice
ok('11 unknown new model priced by family', tzprice.family('claude-opus-9-1') == 'opus' and tzprice.family('claude-haiku-7') == 'haiku')
ok('11 harbor uses alias', 'claude-sonnet-5' not in open(os.path.join(Z, 'bin', 'tzharbor.py')).read())
# 12 trig_remember: fresh handoff decisions/lessons -> notes, deduped, no model call
pr = tempfile.mkdtemp(); os.makedirs(os.path.join(pr, 'docs'))
hf = os.path.join(pr, 'docs', 'HANDOFF.md')
open(hf, 'w').write('# HANDOFF\n- Decided: captions render with the burn-in path only.\n- Lesson: never cut inside a word.\n- ok\n')
ok('12 remember saves decision + lesson lines', tt.remember({'cwd': pr}) == 2 and len(os.listdir(tzremember.memory_dir(pr))) == 2)
ok('12 remember skips an unchanged handoff', tt.remember({'cwd': pr}) == 0)
open(hf, 'a').write('- Lesson: never cut inside a word.\n')
ok('12 remember dedupes a repeated line', tt.remember({'cwd': pr}) == 0 and len(os.listdir(tzremember.memory_dir(pr))) == 2)
ok('12 remember skipped for subagents', tt.remember({'cwd': pr, 'agent_id': 'a'}) == 0)
# 13 trig_minimal: easy prompt -> short hint, once per session; not for broad tasks
mh = tt.minimal({'session_id': 'm1', 'prompt': 'rename foo to bar in x.py'})
ok('13 minimal hint on easy prompt', 'tz minimal' in mh and len(mh) < 200)
ok('13 minimal once per session', tt.minimal({'session_id': 'm1', 'prompt': 'fix the typo in a.md'}) == '')
ok('13 no minimal hint for broad task', tt.minimal({'session_id': 'm2', 'prompt': 'refactor the architecture across all files'}) == '')
# 14 trig_cachealign: warn on volatile CLAUDE.md once per change
cp = tempfile.mkdtemp(); open(os.path.join(cp, 'CLAUDE.md'), 'w').write('Rules\nToday is 2026-12-08 10:15\n')
ca = tt.cachealign({'cwd': cp})
ok('14 cachealign warns on volatile line', 'cachealign' in ca and 'line 2' in ca)
ok('14 cachealign silent when unchanged', tt.cachealign({'cwd': cp}) == '')
# 15 trig_cleanrules: setup suggests tz cleanrules on for a code project only
cr = tempfile.mkdtemp(); open(os.path.join(cr, 'pyproject.toml'), 'w').write('')
ok('15 cleanrules suggested for code project', 'tz cleanrules on' in tt.setup({'cwd': cr}))
dp = tempfile.mkdtemp(); open(os.path.join(dp, 'CLAUDE.md'), 'w').write('x')
ok('15 no cleanrules for non-code project', 'cleanrules' not in tt.setup({'cwd': dp}))
os.environ['TZ_FEAT_TRIG_CLEANRULES'] = '0'
cr2 = tempfile.mkdtemp(); open(os.path.join(cr2, 'go.mod'), 'w').write('')
ok('off: TZ_FEAT_TRIG_CLEANRULES=0', 'cleanrules' not in tt.setup({'cwd': cr2}))
del os.environ['TZ_FEAT_TRIG_CLEANRULES']
os.environ['TZ_FEAT_TRIG_MINIMAL'] = '0'
ok('off: TZ_FEAT_TRIG_MINIMAL=0', tt.minimal({'session_id': 'm9', 'prompt': 'rename a to b'}) == '')
del os.environ['TZ_FEAT_TRIG_MINIMAL']
# off switches + fail open
os.environ['TZ_TRIGGERS'] = '0'
ok('off: TZ_TRIGGERS=0 silences all', tt.prompt({'cwd': proj, 'prompt': 'caption timing render'}) == '' and tt.brief_rules() == '' and tt.remember({'cwd': pr}) == 0)
del os.environ['TZ_TRIGGERS']
os.environ['TZ_FEAT_TRIG_VERIFY'] = '0'
ok('off: TZ_FEAT_TRIG_VERIFY=0', tt.verify({'last_assistant_message': 'Done: /nope/zz/gone.py'}) == '')
ok('fail open on bad input', isinstance(tt.prompt({'cwd': 5, 'prompt': None}), str))
out, ms = guard({'hook_event_name': 'UserPromptSubmit', 'session_id': 's9', 'prompt': 'hello there friend', 'cwd': H}, home=H)
ok('guard prompt hook still answers (%d ms)' % ms, '_raw' not in out)
done()
