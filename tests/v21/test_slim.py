# tzslim: TZ hook notices only on a state change, short wording, merged; content and per-call advice always pass.
import json, os, subprocess, sys, tempfile
from harness import ok, done, Z
import tzslim as s

st = {}
SIZE = ('TOKEN ZOMBIE: chat is %dk tokens past start. Never stop the running task for size: keep going until it is done, the owner '
        'says stop, or a newer owner command overrides it; a new message is added to the work, not a reason to quit. No big reads '
        'or images. Only after the task is finished, offer a fresh session (write the handoff first).')
GATE = 'TOKEN ZOMBIE policy (advice, not a block) [gate]: This looks like publish/commit/push/install/paid work: needs owner approval first.'
a = s.slim('UserPromptSubmit', SIZE % 62 + '\n' + GATE, st)
ok('first: shortened and merged into one line', a.count('TOKEN ZOMBIE') == 1 and 'chat 62k' in a and ' | policy (advice) [gate]' in a and len(a) < len(SIZE % 62))
ok('same 50k step: silent', s.slim('UserPromptSubmit', SIZE % 80 + '\n' + GATE, st) == '')
ok('next 50k step: said again', 'chat 101k' in s.slim('UserPromptSubmit', SIZE % 101, st))
ok('per-call advice always passes', s.slim('PostToolUse', 'TOKEN ZOMBIE loop: Bash same input 3x: stop', st) == s.slim('PostToolUse', 'TOKEN ZOMBIE loop: Bash same input 3x: stop', st) != '')
body = 'TOKEN ZOMBIE: EXPENSIVE: context 90k [actual] >= 20k\ncheckpoint VERIFIED: handoffs/STATE.md\nMANUAL STEP: open a new chat'
ok('notice with a body always passes', 'MANUAL STEP' in s.slim('UserPromptSubmit', body, st) and 'MANUAL STEP' in s.slim('UserPromptSubmit', body, st))
ok('tier line with handoff path not size-deduped', 'Handoff written first' in s.slim('UserPromptSubmit', 'TOKEN ZOMBIE: chat is 114k tokens (hand off now). Handoff written first: /x/h.md (valid).', st))
SPLIT = ('TOKEN ZOMBIE (owner standing order, auto_split): 2 independent tasks in this prompt. Start them in parallel NOW, no card: '
         'start_session initiation user_asked, one session per task (max 4 at once, the rest as cards), cheapest fitting model. Plan: tz split "a" "%s"')
f1 = s.slim('UserPromptSubmit', SPLIT % 'b', st)
f2 = s.slim('UserPromptSubmit', SPLIT % 'c', st)
ok('auto_split: full order once, then short, plan kept', 'user_asked' in f1 and 'max 4' in f1 and 'user_asked' not in f2 and '"c"' in f2 and len(f2) < len(f1))
ok('SessionStart resets what was said', 'gate' in s.slim('SessionStart', GATE, st))
ok('non-TZ text untouched', s.slim('PreToolUse', 'plain text', st) == 'plain text')
old_lean = 'TOKEN ZOMBIE core rules (lean rules). Replies: answer first, terse; no greeting, recap, filler or offers. ' + 'x ' * 900 + 'End with one line: what you skipped or did not check.'
new = s.slim('SessionStart', old_lean, {})
ok('old core rules -> current short text with owner rules', 'never cancels' in new and 'No paid tests' in new and len(new) < len(old_lean))

# live hook: per-session state on disk, keyed by session + agent; off switch
home = tempfile.mkdtemp()
env = dict(os.environ, HOME=home, USERPROFILE=home)
code = 'import sys; sys.path.insert(0, %r); import tzslim; print(repr(tzslim.live({"session_id": sys.argv[1], "agent_id": sys.argv[2]}, "PreToolUse", %r)))' % (os.path.join(Z, 'bin'), GATE)
run = lambda sid, ag, **e: subprocess.run([sys.executable, '-c', code, sid, ag], capture_output=True, text=True, env=dict(env, **e)).stdout.strip()
ok('live: first said', 'gate' in run('s1', ''))
ok('live: repeat silent', run('s1', '') == "''")
ok('live: a subagent has its own state', 'gate' in run('s1', 'ag1'))
ok('live: off switch', 'gate' in run('s1', '', TZ_FEAT_HOOK_SLIM='0'))

# the meter runs on a recorded transcript
pj = os.path.join(home, '.claude', 'projects', 'p'); os.makedirs(pj)
with open(os.path.join(pj, 'c.jsonl'), 'w') as fh:
    for i in (62, 70):
        fh.write(json.dumps({'type': 'attachment', 'attachment': {'type': 'hook_additional_context', 'hookEvent': 'UserPromptSubmit', 'content': [SIZE % i]}}) + '\n')
m = subprocess.run([sys.executable, os.path.join(Z, 'bin', 'tzhooktext.py'), '--after', '--json'], capture_output=True, text=True, env=env)
j = json.loads(m.stdout or '{}')
ok('meter: before > after on a recorded chat', j.get('before_tokens', 0) > j.get('after_tokens', 1) > 0)
done()
