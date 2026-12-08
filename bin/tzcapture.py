#!/usr/bin/env python3
"""tz do remember [TRANSCRIPT.jsonl]: clean-room replacement for claude-mem's auto-capture. No daemon, no LLM, no network, no telemetry.
Reads a chat transcript on demand and saves the capture (asks, files edited, commands, failures) as one note in the project
memory store (tzremember: handoffs/memory/capture-<session>.md, found by `tz note recall`). Old handoffs/capture/*.md stay readable there.
Deterministic extraction only (no summary model), so it costs nothing and never changes model-visible text unless you search it."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CAP = 40  # max asks and max files listed


def newest():
    d = os.path.expanduser('~/.claude/projects/' + os.getcwd().replace('/', '-'))
    fs = sorted(glob.glob(d + '/*.jsonl'), key=os.path.getmtime)
    return fs[-1] if fs else None


def extract(path):
    asks, files, cmds, fails = [], [], 0, []
    for line in open(path, errors='replace', encoding='utf-8'):
        try: m = json.loads(line)
        except ValueError: continue
        c = (m.get('message') or {}).get('content')
        if m.get('type') == 'user' and isinstance(c, str) and not c.startswith('<'):
            asks.append(c.strip().replace('\n', ' ')[:200])
        if not isinstance(c, list): continue
        for b in c:
            if not isinstance(b, dict): continue
            if b.get('type') == 'tool_use':
                i = b.get('input') or {}
                if b.get('name') in ('Edit', 'Write', 'NotebookEdit') and i.get('file_path') and i['file_path'] not in files:
                    files.append(i['file_path'])
                if b.get('name') == 'Bash': cmds += 1
            if b.get('type') == 'tool_result' and b.get('is_error'):
                t = b.get('content')
                fails.append((t if isinstance(t, str) else json.dumps(t))[:160].replace('\n', ' '))
    return asks, files, cmds, fails


def main(a):
    p = a[0] if a else newest()
    if not p or not os.path.exists(p):
        print('no transcript found; pass a .jsonl path', file=sys.stderr); return 2
    asks, files, cmds, fails = extract(p)
    sid = os.path.basename(p)[:-6]
    L = [f'Capture {sid[:12]} (auto, deterministic, no model). bash commands: {cmds}; failed tool calls: {len(fails)}', '', '## Asked']
    L += [f'- {x}' for x in asks[:CAP]] + ['', '## Files edited'] + [f'- {x}' for x in files[:CAP]] + ['', '## Failures'] + [f'- {x}' for x in fails[:10]]
    import tzremember
    r = tzremember.remember('capture ' + sid[:12], '\n'.join(L), ('capture', 'auto'), root=os.getcwd())
    if not r.get('ok'):
        print('capture failed: ' + r.get('reason', ''), file=sys.stderr); return 1
    print(f"wrote {os.path.relpath(r['path'])}: {len(asks)} asks, {len(files)} files, {len(fails)} failures. Search: tz note recall \"words\"")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
