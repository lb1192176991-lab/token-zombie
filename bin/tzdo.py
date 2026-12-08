#!/usr/bin/env python3
"""tz do VERB ARGS: one entry point for every TZ Core job. Picks the right built-in or optional open-source backend itself.
Free, local, no network; an explicit verb is the consent (safe verbs need no `tz oss on`). Lossy/risky ones stay gated.
Verbs: map [DIR] [--deep] | find WORDS | sym outline|find|body|refs FILE.. | pack DIR | read FILE | convert FILE | big -- CMD |
 plan | memory WORDS | remember [TRANSCRIPT] | keepwarm --minutes M --ctx T | finish --test CMD | mutate FILE --test CMD | judge [--yes] | sizes URL | verify [100x ARGS] | hud | loopeval [smoke|skill] | rules | cache | cost | check | shrink FILE [--lossy] | local summarize|classify.. | status"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, subprocess, sys

B = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
tz = lambda *a: [PY, os.path.join(B, 'tz'), *a]
oss = lambda n, *a: [PY, os.path.join(B, f'tzoss_{n}.py'), *a]
LOSSY = ('llmlingua',)  # changes model-visible text: needs `tz oss on llmlingua`


def route(v, a):
    """-> list of argv lists run in order (first failure stops), or None."""
    if v == 'map':
        return [oss('graph', 'map', *[x for x in a if x != '--deep'])] if '--deep' in a else [tz('graph', 'build')]
    if v == 'find': return [tz('graph', 'q', *a)]
    if v == 'sym': return [oss('symbols', *a)]
    if v == 'pack': return [oss('repomix', 'pack', *a)]
    if v == 'read': return [tz('read', *a)]
    if v == 'convert': return [oss('markitdown', 'convert', *a)]
    if v == 'big': return [oss('contextmode', 'run', *a)]
    if v == 'plan': return [tz('planfiles', *a)]
    if v == 'memory': return [tz('mem', *a)]
    if v == 'cache': return [tz('cache', *a)]
    if v == 'cost': return [tz('money', *a)]
    if v == 'check': return [tz('ledger'), tz('skillaudit'), tz('hookcap'), tz('handoffcheck'), tz('logchain')]
    if v == 'remember': return [[PY, os.path.join(B, 'tzcapture.py'), *a]]  # clean-room claude-mem auto-capture, no daemon/LLM
    if v == 'keepwarm': return [oss('cachetax', 'plan', *a)]  # plan only, sends nothing
    if v in ('verify', '100x'): return [oss('100x', *a)]  # 100x CLI: status | report | doctor ...
    if v == 'finish': return [[PY, os.path.join(B, 'tzfinish.py'), *a]]  # done message from evidence; refuses on gaps
    if v == 'mutate': return [[PY, os.path.join(B, 'tzmutate.py'), *a]]  # plant a bug, expect the test to fail, restore
    if v == 'judge': return [[PY, os.path.join(B, 'tzjudge.py'), *a]]  # Codex reviews the diff; needs --yes
    if v == 'sizes': return [['node', os.path.join(B, 'tzsizes.js'), *a]]  # screen-size sweep
    if v == 'hud': return [oss('hud', *a)]  # reads statusline JSON on stdin
    if v == 'loopeval': return [oss('loopkit', *(a or ['smoke']))]
    if v == 'rules': return [oss('ponytail', 'rules')]
    if v == 'local': return [oss('llama', *a)]
    if v == 'shrink':
        f = [x for x in a if x != '--lossy']
        return [oss('llmlingua', 'compress', *f)] if '--lossy' in a else [oss('caveman', 'detect', *f)]
    return None


def main(argv=None):
    a = sys.argv[1:] if argv is None else list(argv)
    if not a or a[0] in ('-h', '--help'):
        print(__doc__); return 0
    v, rest = a[0], a[1:]
    if v == 'status':
        return subprocess.call(tz('oss', 'status'))
    cmds = route(v, rest)
    if cmds is None:
        print(f"unknown verb '{v}'. Run: tz do", file=sys.stderr); return 2
    if v == 'shrink' and '--lossy' in rest:
        import tzoss
        if not tzoss._load().get('llmlingua'):
            print("lossy shrink is off. Enable with: tz oss on llmlingua", file=sys.stderr); return 2
    rc = 0
    for c in cmds:
        rc = subprocess.call(c)
        if rc and v != 'check':
            return rc
    return rc


if __name__ == '__main__':
    sys.exit(main())
