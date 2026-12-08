#!/usr/bin/env python3
"""tzoss_mem: optional, OFF-by-default adapter for file-based planning memory (planning-with-files, MIT, OthmanAdi).
Uses its unmodified templates from third_party/planning-with-files/templates; own small stdlib reader for the
phase gate. No hook, daemon, MCP tool or model call; does not replace `tz mem` (bin/tzmem.py, handoffs search).
  tzoss_mem.py init [DIR]     copy task_plan.md, findings.md, progress.md into DIR (default ./.tzplan); never overwrites
  tzoss_mem.py status [DIR]   phase counts + next step, a few lines
  tzoss_mem.py gate [DIR]     exit 0 only when every phase is `complete` and no `- [ ]` item is left; else exit 1
  tzoss_mem.py claude-mem     says why claude-mem (Apache-2.0, thedotmack) is not wired: it runs a localhost:37777
                              daemon and an LLM compression pass that costs model usage, plus setup telemetry
Idea ported (clean, not copied): the completion gate = status field AND unchecked boxes must both agree.
shortcut: Markdown is parsed by regex on `**Status:**` and `- [ ]`; upgrade if plans use another layout."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, '..', 'third_party', 'planning-with-files', 'templates')
FILES = ('task_plan.md', 'findings.md', 'progress.md')
CLAUDE_MEM = ("claude-mem is not wired into TZ Core: it starts a worker daemon on localhost:37777, compresses memory with "
              "an LLM (costs usage) and has setup telemetry/cloud sync. Use `tz mem` or tzoss_mem.py plan files instead.")


def plan_dir(argv):
    return os.path.abspath(argv[0] if argv else '.tzplan')


def read_plan(d):
    p = os.path.join(d, 'task_plan.md')
    try:
        return open(p, encoding='utf-8').read()
    except OSError:
        return None


def parse(text):
    st = re.findall(r'\*\*Status:\*\*\s*(\w+)', text)
    return {'pending': st.count('pending'), 'in_progress': st.count('in_progress'), 'complete': st.count('complete'),
            'open_items': len(re.findall(r'^\s*- \[ \]', text, re.M)), 'phases': len(st)}


def nxt(text):
    m = re.search(r'## Next Step\s*\n(?:.*\n)*?\n(.+)', text)
    return m.group(1).strip() if m else ''


def main(argv):
    cmd = argv[0] if argv else ''
    rest = argv[1:]
    if cmd == 'init':
        d = plan_dir(rest)
        os.makedirs(d, exist_ok=True)
        for f in FILES:
            src, dst = os.path.join(TPL, f), os.path.join(d, f)
            if os.path.exists(dst):
                print('kept', dst)
            elif os.path.exists(src):
                shutil.copyfile(src, dst)
                print('created', dst)
            else:
                print('template missing:', src)
                return 1
        return 0
    if cmd in ('status', 'gate'):
        t = read_plan(plan_dir(rest))
        if t is None:
            print('no task_plan.md in', plan_dir(rest))
            return 1
        c = parse(t)
        done = c['phases'] > 0 and c['complete'] == c['phases'] and c['open_items'] == 0
        if cmd == 'status':
            print('phases %d: %d complete, %d in_progress, %d pending; open items %d' % (
                c['phases'], c['complete'], c['in_progress'], c['pending'], c['open_items']))
            print('next:', nxt(t) or '-')
            return 0
        print('GATE', 'PASS' if done else 'FAIL', c)
        return 0 if done else 1
    if cmd == 'claude-mem':
        print(CLAUDE_MEM)
        return 0
    print('usage: tzoss_mem.py init [DIR] | status [DIR] | gate [DIR] | claude-mem')
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
