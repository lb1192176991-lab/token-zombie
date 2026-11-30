#!/usr/bin/env python3
"""Dynamic audit: run each hook event once on a fixture repo with default settings and list the tz modules the hook actually imported (lazy imports only
happen when the code path ran). Prints JSON {event: {modules: [...], ms_median: n}}. Free, local, no network. Usage: audit_dynamic.py [ROOT]"""
import json, os, subprocess, sys, tempfile, time
R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..'))
H = tempfile.mkdtemp(); P = os.path.join(H, 'proj'); os.makedirs(P)
for c in (['git', 'init', '-q'], ['git', 'config', 'user.email', 'a@b'], ['git', 'config', 'user.name', 'a']):
    subprocess.run(c, cwd=P)
open(os.path.join(P, 'a.py'), 'w').write('def f():\n    pass\n'); subprocess.run(['git', 'add', '-A'], cwd=P); subprocess.run(['git', 'commit', '-qm', 'x'], cwd=P)
TP = os.path.join(H, 't.jsonl')
open(TP, 'w').write(json.dumps({'type': 'user', 'message': {'role': 'user', 'content': 'please fix a.py'}}) + '\n' + json.dumps({'type': 'assistant', 'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': 'Done, all fixed.'}]}}) + '\n')
base = {'session_id': 'aud1', 'cwd': P, 'transcript_path': TP}
EV = {'SessionStart': ('tz-start.py', dict(base, hook_event_name='SessionStart', source='startup')),
      'UserPromptSubmit': ('tz-guard.py', dict(base, hook_event_name='UserPromptSubmit', prompt='fix the bug in a.py then search all files for f')),
      'PreToolUse(Bash)': ('tz-guard.py', dict(base, hook_event_name='PreToolUse', tool_name='Bash', tool_input={'command': 'ls'})),
      'PreToolUse(Read)': ('tz-guard.py', dict(base, hook_event_name='PreToolUse', tool_name='Read', tool_input={'file_path': os.path.join(P, 'a.py')})),
      'PostToolUse(Bash)': ('tz-guard.py', dict(base, hook_event_name='PostToolUse', tool_name='Bash', tool_input={'command': 'ls'}, tool_response={'stdout': 'a.py\n'})),
      'Stop': ('tz-guard.py', dict(base, hook_event_name='Stop', last_assistant_message='Done, all fixed.'))}
RUN = ('import sys,runpy,json,os\nsys.path.insert(0,%r)\nsys.argv=[sys.argv[1]]\n'
       'try:\n runpy.run_path(sys.argv[0],run_name="__main__")\nexcept SystemExit:\n pass\n'
       'sys.stderr.write("MODS:"+json.dumps(sorted(m for m in sys.modules if m.startswith("tz"))))\n') % os.path.join(R, 'bin')
out = {}
env = dict(os.environ, HOME=H, TZ_HOME=os.path.join(H, 'tzh'), CLAUDE_PLUGIN_ROOT=R, TZ_FRESH_BG='0')
for ev, (script, data) in EV.items():
    ms, mods = [], []
    for i in range(5):
        t = time.perf_counter()
        r = subprocess.run([sys.executable, '-c', RUN.replace('sys.argv=[sys.argv[1]]', 'sys.argv=[%r]' % os.path.join(R, 'bin', script))], input=json.dumps(dict(data, session_id='aud%d' % i, nonce=time.time())), capture_output=True, text=True, env=env, timeout=60)
        ms.append((time.perf_counter() - t) * 1000)
        if i == 0 and 'MODS:' in r.stderr:  # later runs of an identical event are skipped by the duplicate-hook guard
            mods = json.loads(r.stderr.split('MODS:')[-1])
    out[ev] = {'modules': mods, 'ms_median': round(sorted(ms)[2])}
print(json.dumps(out))
