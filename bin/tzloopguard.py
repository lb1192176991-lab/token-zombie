#!/usr/bin/env python3
"""`tz loopguard`: stop loops instead of burning tokens (own code, stdlib only; reuses tzchoice for the owner question).
observe(data, sid) is called by a PostToolUse hook (docs/HOOK-SNIPPETS.md, 'loop guard'). It keeps a short window of calls and
detects: same call repeated, same error repeated, retry storm (mostly errors), no-progress (nothing new for many calls),
runaway subagents (too many Agent/Task calls). On a trip it returns ONE instruction line: stop, summarise what was tried,
ask the owner with AskUserQuestion. Then the window resets so it never nags. Fails open: never raises, '' when fine.
  tz loopguard status | reset | check          State: $TZ_HOME/loopguard-<sid>.json (default ~/.claude/token-zombie)"""
import hashlib, json, os, sys, time

SAME_CALL, SAME_ERR, STORM, STORM_WIN, NO_PROGRESS, AGENTS, AGENT_WIN = 4, 3, 5, 6, 10, 6, 600
WRITES = ('Edit', 'Write', 'NotebookEdit', 'MultiEdit')


def _path(sid):
    base = os.environ.get('TZ_HOME') or os.path.join(os.path.expanduser('~'), '.claude', 'token-zombie')
    return os.path.join(base, 'loopguard-%s.json' % ''.join(c for c in str(sid or 'default') if c.isalnum() or c in '-_')[:40])


def _load(sid):
    try:
        d = json.load(open(_path(sid), encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _h(x):
    return hashlib.sha1(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:10]


def _err_text(resp):
    s = json.dumps(resp, default=str) if not isinstance(resp, str) else resp
    low = s.lower()
    if isinstance(resp, dict) and (resp.get('is_error') or resp.get('error') or resp.get('interrupted')):
        return s[:300]
    if any(k in low[:600] for k in ('traceback', 'error:', 'command not found', 'no such file', 'permission denied', 'exit code 1', 'failed')):
        return s[:300]
    return ''


def detect(calls, now=None):
    """calls: [{t, sig, err, w, a}] oldest first -> (kind, detail) or None."""
    now = now or time.time()
    if len(calls) >= SAME_CALL and len({c['sig'] for c in calls[-SAME_CALL:]}) == 1:
        return 'same-call', 'the same %s call %d times in a row' % (calls[-1]['tool'], SAME_CALL)
    errs = [c['err'] for c in calls[-SAME_ERR:] if c['err']]
    if len(errs) == SAME_ERR and len(set(errs)) == 1:
        return 'same-error', 'the same error %d times: %s' % (SAME_ERR, errs[0][:120])
    if len(calls) >= STORM_WIN and sum(1 for c in calls[-STORM_WIN:] if c['err']) >= STORM:
        return 'retry-storm', '%d of the last %d calls failed' % (sum(1 for c in calls[-STORM_WIN:] if c['err']), STORM_WIN)
    if len(calls) >= NO_PROGRESS:
        w = calls[-NO_PROGRESS:]
        earlier = {c['sig'] for c in calls[:-NO_PROGRESS]}
        if not any(c['w'] and not c['err'] for c in w) and all(c['sig'] in earlier or c['sig'] in {x['sig'] for x in w[:i]} for i, c in enumerate(w)) and earlier:
            return 'no-progress', 'last %d calls repeated earlier ones, no edit or new step' % NO_PROGRESS
    ag = [c for c in calls if c['a'] and now - c['t'] <= AGENT_WIN]
    if len(ag) >= AGENTS:
        return 'runaway-subagents', '%d subagents started in %d minutes' % (len(ag), AGENT_WIN // 60)
    return None


def observe(data, sid=None):
    """data: PostToolUse JSON (tool_name, tool_input, tool_response). -> instruction line or ''."""
    try:
        sid = sid or data.get('session_id')
        st = _load(sid)
        tool = data.get('tool_name') or ''
        calls = st.get('calls', [])
        calls.append({'t': time.time(), 'tool': tool, 'sig': tool + _h(data.get('tool_input')), 'err': _err_text(data.get('tool_response')),
                      'w': tool in WRITES, 'a': tool in ('Agent', 'Task')})
        calls = calls[-40:]
        hit = detect(calls)
        out = ''
        if hit:
            kind, detail = hit
            import tzchoice
            key = 'loopguard:%s:%s:%d' % (sid, kind, st.get('trips', 0))
            out = ('TOKEN ZOMBIE loop guard: STOP. You are looping (%s). Do not run another call of that kind. First write 3 lines: what you tried, '
                   'what each attempt returned, and your best guess why it fails. ' % detail) + (tzchoice.ask(
                key, 'Loop detected (%s). How should I continue?' % detail,
                ['Try a different approach (you suggest which)', 'Stop here and hand over what I found', 'Keep going as is (one more try)'],
                'Stop here and hand over what I found', 'Loop guard') or 'Ask the owner what to do next.')
            st['trips'] = st.get('trips', 0) + 1
            calls = []
        st['calls'] = calls
        os.makedirs(os.path.dirname(_path(sid)), exist_ok=True)
        json.dump(st, open(_path(sid), 'w', encoding='utf-8'))
        return out
    except Exception:
        return ''


def main(argv):
    c = argv[0] if argv else 'status'
    sid = os.environ.get('CLAUDE_SESSION_ID') or 'default'
    if c == 'status':
        st = _load(sid); cl = st.get('calls', [])
        print('loop guard: %d calls in window, %d trips, %d errors. Limits: same call %d, same error %d, storm %d/%d, no-progress %d, subagents %d/%dmin'
              % (len(cl), st.get('trips', 0), sum(1 for x in cl if x['err']), SAME_CALL, SAME_ERR, STORM, STORM_WIN, NO_PROGRESS, AGENTS, AGENT_WIN // 60))
    elif c == 'reset':
        try:
            os.remove(_path(sid))
        except OSError:
            pass
        print('loop guard reset')
    elif c == 'check':
        try:
            data = json.loads(sys.stdin.read() or '{}')
        except ValueError:
            data = {}
        print(observe(data, sid))
    else:
        print('usage: tz loopguard status | reset | check (check reads a PostToolUse JSON on stdin)'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
