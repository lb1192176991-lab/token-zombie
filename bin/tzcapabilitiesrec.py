#!/usr/bin/env python3
"""Per-project capability recommender + minimal profile + opt-in clean-code rules (stdlib only, no network, no model call).
API (importable by other parts):
  recommend(project_dir, home=None) -> {"skills": [...], "park": [...], "hooks": [...], "mcp": [...], "signals": [...], "cleanrules": tip or ""}
      skills: installed skills this project needs; park: installed skills it does not need (park with `tz ondemand off`).
      Changes nothing. Protected essentials (tzondemand.PROTECT) are never listed in park.
  minimal_check(task) -> {"fits": bool, "reason": str};  MINIMAL_PROMPT: the short one-tool prompt.
CLI (dispatcher wiring is the integrator's job, see docs/absorb/p4.md):
  python3 bin/tzcapabilitiesrec.py [DIR] [--json]          recommend
  python3 bin/tzcapabilitiesrec.py minimal [--check TASK] [--json]
  python3 bin/tzcapabilitiesrec.py cleanrules on|off       copy/remove the opt-in clean-code skill in ~/.claude/skills
"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzcap
import tzondemand

HERE = os.path.dirname(os.path.abspath(__file__))
OPT = os.path.join(os.path.dirname(HERE), 'catalog', 'optional', 'tz-clean-code')
RULE = 'tz-clean-code'
# project file -> words describing the work (matched against installed skill names and descriptions)
SIGNALS = {
    'package.json': 'javascript typescript node npm package test build',
    'pyproject.toml': 'python pytest module package test',
    'requirements.txt': 'python pip script test',
    'Cargo.toml': 'rust cargo crate test',
    'go.mod': 'go golang module test',
    'Package.swift': 'swift ios app xcode simulator',
    'Dockerfile': 'docker container deploy',
    '.github': 'ci workflow github pull request review',
    '.mcp.json': 'mcp server tool',
    'index.html': 'website html css landing page design',
}
CODE = ('package.json', 'pyproject.toml', 'requirements.txt', 'Cargo.toml', 'go.mod', 'Package.swift')
VIDEO = re.compile(r'\.(mp4|mov|prproj|wav|mp3)$', re.I)
MINIMAL_PROMPT = ('You work in one bash tool. Think briefly, then act.\n'
                  'Read only what the task needs. Edit the smallest set of files.\n'
                  'Run the one check that proves the change, then report what you ran and what it showed.\n'
                  'Say what you did not verify. Keep replies short.')
BROAD = re.compile(r'\b(refactor|migrate|architecture|redesign|across|all files|multi|rewrite|design system|several|every)\b', re.I)


def _signals(project_dir):
    try:
        names = os.listdir(project_dir)
    except OSError:
        return [], ''
    found, words = [], []
    for f, w in SIGNALS.items():
        if f in names:
            found.append(f)
            words.append(w)
    if any(VIDEO.search(n) for n in names):
        found.append('media files')
        words.append('video footage captions edit audio')
    return found, ' '.join(words)


def recommend(project_dir, home=None):
    home = home or os.path.expanduser('~')
    inv = tzcap.inventory(home)
    found, text = _signals(os.path.abspath(project_dir))
    matched = {n for n, how, _ in tzcap.advise(inv, text, n=50) if how.startswith('installed')} if text else set()
    skills = [s for s in inv['skills'] if s['name'] not in tzondemand.PROTECT and not s.get('hidden')]
    keep = sorted({s['name'] for s in skills if s['name'] in matched})
    park = sorted({s['name'] for s in skills if s['name'] not in matched})
    st = tzcap._json(os.path.join(home, '.claude', 'settings.json'))
    hooks = [f"{ev}: {h.get('command') or h.get('type', '?')}" for ev, gs in (st.get('hooks') or {}).items()
             for g in gs for h in g.get('hooks', [])]
    code = any(f in found for f in CODE)
    tip = ('Code project: optional clean-code rules skill: tz cleanrules on (suggestion only).'
           if code and not os.path.isdir(os.path.join(home, '.claude', 'skills', RULE)) else '')
    return {'skills': keep, 'park': park, 'hooks': hooks, 'mcp': inv['mcp'], 'signals': found, 'cleanrules': tip}


def minimal_check(task):
    if not task.strip():
        return {'fits': False, 'reason': 'empty task'}
    if len(task.split()) <= 25 and not BROAD.search(task):
        return {'fits': True, 'reason': 'simple task: short, no broad words'}
    return {'fits': False, 'reason': 'task looks multi-file or open-ended: keep the normal prompt and skills'}


def cleanrules(on, home=None):
    home = home or os.path.expanduser('~')
    dst = os.path.join(home, '.claude', 'skills', RULE)
    if on:
        if not os.path.isfile(os.path.join(OPT, 'SKILL.md')):
            return 'rules skill source missing: catalog/optional/tz-clean-code'
        if os.path.exists(dst):
            return f'already on: {dst}'
        shutil.copytree(OPT, dst)
        return f'on: copied to {dst}. Open a new chat to load it.'
    if not os.path.isdir(dst):
        return 'already off'
    shutil.rmtree(dst)
    return f'off: removed {dst}'


def _text_recommend(r):
    return [f'project signals: {", ".join(r["signals"]) or "none found (generic)"}',
            f'keep loaded ({len(r["skills"])}): {", ".join(r["skills"]) or "none"}',
            f'park candidates ({len(r["park"])}): {", ".join(r["park"][:15]) or "none"}'
            + (' ...' if len(r['park']) > 15 else ''),
            f'mcp servers configured: {", ".join(r["mcp"]) or "none"} (listed, not costed)',
            *([r['cleanrules']] if r.get('cleanrules') else []),
            'nothing changed. Park with tz ondemand off NAME (verified step); a running chat keeps skills it already loaded.']


USAGE = ('usage: tz recommend [DIR] [--json]   skills to keep/park, hooks, MCP (changes nothing)\n'
         '       tz minimal [--check "TASK"] [--json]   short one-tool prompt for simple tasks\n'
         '       tz cleanrules on|off')


def main(argv):
    if '--help' in argv or '-h' in argv:
        print(USAGE)
        return 0
    as_json = '--json' in argv
    argv = [a for a in argv if a != '--json']
    if argv[:1] == ['minimal']:
        if argv[1:2] == ['--check']:
            r = minimal_check(' '.join(argv[2:]))
            out = r if as_json else [('minimal profile: fits. ' if r['fits'] else 'full profile: ') + r['reason']] + ([MINIMAL_PROMPT] if r['fits'] else [])
        else:
            out = {'prompt': MINIMAL_PROMPT} if as_json else [MINIMAL_PROMPT]
    elif argv[:1] == ['cleanrules'] and argv[1:2] in (['on'], ['off']):
        msg = cleanrules(argv[1] == 'on')
        out = {'result': msg} if as_json else [msg]
    elif argv[:1] == ['cleanrules']:
        print('usage: cleanrules on|off', file=sys.stderr)
        return 2
    else:
        r = recommend(argv[0] if argv else os.getcwd())
        out = r if as_json else _text_recommend(r)
    print(json.dumps(out, ensure_ascii=False) if as_json else '\n'.join(out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
