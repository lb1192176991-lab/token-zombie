#!/usr/bin/env python3
"""tzsession: automatic handoff -> fresh session -> parallel work (own code, stdlib + git; no model call, no network).
A hook cannot open a chat; it can (1) write the handoff itself and (2) hand Claude one instruction line. Whether Claude may start sessions
without a card is the owner's standing choice `autosession` (tz choice): always | ask | never, asked once in chat.
  handoff(cwd, task)        writes/updates handoffs/<date>.md block: Done / Left / Next / Changed / Tests (<=30 lines), returns path
  valid(path)               True when the last block has all five sections and <=30 lines
  size_line(data, k)        threshold line (60k expensive / 100k hand off) for the prompt hook; handoff is written FIRST; once per tier per chat
  disjoint(tasks, cwd)      groups tasks by file overlap (named paths + tz graph matches): independent groups run in parallel (max 4), overlapping tasks share one session
  split_text(tasks, cwd)    the instruction line for `tz split` / auto_split, policy-aware
  merge_list(cwd)           branches of the child sessions + the question to ask before merging
shortcut: file sets come from paths named in the task text; two tasks naming no files fall in separate groups (assumed independent), upgrade by asking the owner when a task names nothing."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import hashlib, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
MAXPAR = 4
TIERS = (60, 100)  # k tokens: expensive, hand off


def _git(cwd, *a):
    try:
        r = subprocess.run(['git', '-C', cwd] + list(a), capture_output=True, text=True, timeout=6)
        return r.stdout.rstrip('\n') if r.returncode == 0 else ''
    except Exception:
        return ''


def policy():
    try:
        import tzchoice
        v = (tzchoice.get('autosession') or '').lower()
        return 'always' if v.startswith('always') or v.startswith('yes') else 'never' if v.startswith('never') else 'ask' if v else ''
    except Exception:
        return ''


def handoff(cwd, task='', now=None):
    """Append a dated block to handoffs/YYYY-MM-DD.md (own facts from git; <=30 lines). Returns the path."""
    now = now or time.time()
    d = os.path.join(cwd, 'handoffs')
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, time.strftime('%Y-%m-%d', time.localtime(now)) + '.md')
    done = _git(cwd, 'log', '--since=midnight', '--format=%h %s', '-n', '6').splitlines()
    ch = [l[3:] for l in _git(cwd, 'status', '--short').splitlines()][:10]
    test = ''
    try:
        import hashlib as h
        lp = os.path.expanduser('~/.claude/token-zombie/last-' + h.sha1(cwd.encode()).hexdigest()[:10] + '.md')
        for l in open(lp, encoding='utf-8').read().splitlines():
            if l.startswith('Last test:'):
                test = l[10:].strip()
    except Exception:
        pass
    blk = ['## Auto handoff %s' % time.strftime('%H:%M', time.localtime(now)),
           'Done: ' + ('; '.join(x[:70] for x in done) or 'nothing committed yet'),
           'Left: ' + (task[:160] or 'see Next'),
           'Next: continue from handoffs/STATE.md; run `tz resume` first',
           'Changed: ' + (', '.join(ch) or 'clean tree'),
           'Tests: ' + (test or 'none recorded (run the project tests before claiming done)')]
    pre = '\n' if os.path.exists(p) and os.path.getsize(p) else ''
    with open(p, 'a', encoding='utf-8') as f:
        f.write(pre + '\n'.join(blk)[:2400] + '\n')
    try:
        import tzcont
        tzcont.write_state(cwd)
    except Exception:
        pass
    return p


def valid(path):
    try:
        t = open(path, encoding='utf-8').read()
        blk = t.split('## Auto handoff')[-1]
        return all(re.search(r'^%s:' % s, blk, re.M) for s in ('Done', 'Left', 'Next', 'Changed', 'Tests')) and len(blk.splitlines()) <= 30
    except Exception:
        return False


def _stamp(sid, tier):
    base = os.environ.get('TZ_HOME') or os.path.expanduser('~/.claude/token-zombie')
    p = os.path.join(base, 'sess-%s-%d' % (re.sub(r'\W', '', sid or 'x'), tier))
    if os.path.exists(p):
        return False
    os.makedirs(base, exist_ok=True)
    open(p, 'w', encoding='utf-8').close()
    return True


def size_line(data, k):
    """'' unless this chat just crossed a tier; then the handoff is written and ONE line says what to do (policy-aware)."""
    try:
        from tzlib import feature
        if not feature('auto_session'):
            return ''
        tier = max([t for t in TIERS if k >= t] or [0])
        if not tier or not _stamp(data.get('session_id'), tier):
            return ''
        cwd = data.get('cwd') or os.getcwd()
        p = handoff(cwd, re.sub(r'\s+', ' ', data.get('prompt') or '')[:140])
        pol = policy()
        base = 'TOKEN ZOMBIE: chat is %dk tokens (%s). A NEW task goes to a fresh session, the unfinished one continues. Handoff written first: %s (%s). ' % (k, 'expensive' if tier == 60 else 'hand off now', p, 'valid' if valid(p) else 'check it')
        if tier == 60 and pol != 'always':
            return base + 'If this prompt continues the unfinished task keep going; if it is a NEW task, start it in a fresh chat.'
        if pol == 'always':
            return base + ('Owner standing permission (autosession=always): finish the current step, then start the fresh session yourself with mcp__ccd_session__start_session '
                           '(initiation user_asked, context fresh, brief: "read %s and handoffs/STATE.md, run tz resume, continue: <task>"), no card. Report one line: session link.' % p)
        if pol == 'never':
            return base + 'Tell the owner once, at a safe point: "new chat, say: read %s and continue".' % p
        import tzchoice
        q = tzchoice.ask('autosession', 'May TOKEN ZOMBIE always start fresh sessions for you automatically (handoff written first)?',
                         ['yes always', 'ask each time', 'never'], 'ask each time', 'Fresh chats')
        return base + 'At the next safe point offer a fresh session (card). ' + (q.replace('tz choice set autosession "<chosen>"', 'tz choice set autosession "yes always|ask each time|never"') if q else '')
    except Exception:
        return ''


def limit_line(data):
    """'' unless plan usage (last statusline reading) is at plan_warn or more; then the handoff is written FIRST and ONE line says finish the step, hand off before the limit. Once per 10-point band per chat."""
    try:
        from tzlib import feature
        import tzroute
        if not feature('auto_session'):
            return ''
        pct, st, rs = tzroute.limit_state()
        if st not in ('warn', 'stop') or not _stamp((data.get('session_id') or 'x') + 'L', pct // 10):
            return ''
        p = handoff(data.get('cwd') or os.getcwd(), re.sub(r'\s+', ' ', data.get('prompt') or '')[:140])
        return ('TOKEN ZOMBIE: plan usage %d%% (%s)%s. Handoff written first: %s. Finish only the active step; no new subagents or big reads. '
                'Then end this chat with "continue after the reset: read %s and run tz resume"%s. tz cannot bypass provider limits.'
                % (pct, 'STOP zone' if st == 'stop' else 'near the limit', ' [' + rs + ']' if rs else '', p, p,
                   '; Haiku/Sonnet only until then (/model sonnet)' if st == 'warn' else ''))
    except Exception:
        return ''


COMPACT_K = 500


def compact_line(data, k):
    """'' below 500k tokens; above it once per chat: compact only when the task is DONE and reported (never mid-task). Auto-compact window is 500000 (CLAUDE_CODE_AUTO_COMPACT_WINDOW)."""
    try:
        from tzlib import feature
        if not feature('auto_session') or k < COMPACT_K or not _stamp((data.get('session_id') or 'x') + 'C', 1):
            return ''
        return ('TOKEN ZOMBIE: chat is %dk tokens (auto-compact at 500k). Do NOT stop mid-task. When the task is finished and reported, say once: '
                '"Type /compact now" (or run `tz compact` for the continuation note first); a new task goes to a fresh chat.' % k)
    except Exception:
        return ''


PATH = re.compile(r'(?<![\w/.])((?:[\w.-]+/)*[\w.-]+\.(?:py|js|ts|tsx|jsx|sh|md|json|css|html|rs|go|swift))\b')


def files_of(task, cwd):
    fs = set(PATH.findall(task))
    return fs  # shortcut: only files named in the task count; a task naming none is assumed independent. Upgrade: tz graph matches (too many false overlaps on words like 'tests')


def disjoint(tasks, cwd=None):
    """-> {'groups': [{'tasks': [...], 'files': [...]}], 'parallel': n, 'serial_merged': m}. Tasks whose file sets overlap share a group (one session)."""
    cwd = cwd or os.getcwd()
    gs = []
    for t in tasks:
        fs = files_of(t, cwd)
        hit = [g for g in gs if g['files'] & fs]
        if hit:
            g = hit[0]
            g['tasks'].append(t); g['files'] |= fs
            for o in hit[1:]:  # bridge: merge groups this task connects
                g['tasks'] += o['tasks']; g['files'] |= o['files']; gs.remove(o)
        else:
            gs.append({'tasks': [t], 'files': set(fs)})
    return {'groups': [{'tasks': g['tasks'], 'files': sorted(g['files'])} for g in gs], 'parallel': min(len(gs), MAXPAR), 'serial_merged': len(tasks) - len(gs)}


def split_text(tasks, cwd=None):
    """Instruction line for several independent tasks, policy-aware. Never starts two writers on the same files."""
    cwd = cwd or os.getcwd()
    d = disjoint(tasks, cwd)
    gs = d['groups']
    plan = '; '.join('S%d: %s [files: %s]' % (i, ' + '.join(t[:40] for t in g['tasks']), ', '.join(g['files'][:4]) or 'unnamed') for i, g in enumerate(gs, 1))
    pol = policy()
    common = ('Max %d sessions at once (extra groups wait), each in its own git worktree/branch, brief = its task + handoff path only, never two writers on the same files '
              '(overlapping tasks are already merged into one session). When all finish: `tz sessions` lists the branches; ask before merging; push only after the owner OK. '
              'Report one line per child session (link + status). Plan: ' % MAXPAR) + plan
    if pol == 'always':
        return 'TOKEN ZOMBIE (autosession=always, owner standing permission): %d independent group(s). Handoff first (tz handoff), then start them now with mcp__ccd_session__start_session (initiation user_asked). %s' % (len(gs), common)
    if pol == 'never':
        return 'TOKEN ZOMBIE: %d independent group(s) but autosession=never: do not start sessions. Tell the owner the plan and the one-line new-chat command for each. %s' % (len(gs), common)
    import tzchoice
    q = tzchoice.ask('autosession', 'May TOKEN ZOMBIE always start fresh sessions for you automatically (handoff written first)?', ['yes always', 'ask each time', 'never'], 'ask each time', 'Fresh chats')
    return ('TOKEN ZOMBIE: %d independent group(s). Propose each as its own session card (start_session own_initiative); standing permission not given. %s' % (len(gs), common)
            + (' ' + q.replace('tz choice set autosession "<chosen>"', 'tz choice set autosession "yes always|ask each time|never"') if q else ''))


def merge_list(cwd):
    br = [l.split()[-1].strip('[]') for l in _git(cwd, 'worktree', 'list').splitlines()[1:]]
    if not br:
        return 'no child worktrees: nothing to merge'
    import tzchoice
    key = 'merge:' + hashlib.sha1(','.join(sorted(br)).encode()).hexdigest()[:8]
    q = tzchoice.ask(key, 'Merge these child branches into the current branch now (%s)?' % ', '.join(br), ['merge', 'not yet'], 'not yet', 'Merge')
    return 'child branches: %s\n%s' % (', '.join(br), q or 'merge question already answered: ' + str(tzchoice.get(key)))


def main(argv):
    c = argv[0] if argv else 'merge'
    if c == 'merge':
        print(merge_list(os.getcwd()))
    elif c == 'plan' and len(argv) > 1:
        print(split_text(argv[1:]))
    elif c == 'handoff':
        p = handoff(os.getcwd(), ' '.join(argv[1:])); print(p, 'valid' if valid(p) else 'INVALID')
    else:
        print('usage: tz sessions [merge] | plan "task A" "task B" | handoff [task]'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
