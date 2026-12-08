#!/usr/bin/env python3
"""`tz ralph`: persistent-loop state for a Stop hook (non-hook half; stdlib). Clean-room from the public README of
anthropics/claude-plugins-official ralph-loop (Apache-2.0); no code copied. Always bounded: max iterations is required.
  tz ralph start "PROMPT" [--max N] [--promise TEXT] | status | cancel
decide(last_text) is for the Stop hook (docs/HOOK-SNIPPETS.md): returns a block reason that feeds the same prompt back, or
None to let Claude stop (promise seen, max reached, or no loop). State: <cwd>/.claude/tz-ralph.json. Never starts on its own."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, re, sys, time

DEFAULT_MAX = 10


def _p(d=None):
    return os.path.join(d or os.getcwd(), '.claude', 'tz-ralph.json')


def _load(d=None):
    try:
        return json.load(open(_p(d), encoding='utf-8'))
    except Exception:
        return None


def _save(s, d=None):
    os.makedirs(os.path.dirname(_p(d)), exist_ok=True)
    json.dump(s, open(_p(d), 'w', encoding='utf-8'), indent=1)


def decide(last_text, d=None):
    """-> reason string to block the Stop (loop goes on) or None (stop allowed; state cleared). Fails open."""
    try:
        s = _load(d)
        if not s or not s.get('active'):
            return None
        pr = s.get('promise')
        done = bool(pr) and re.search(r'<promise>\s*%s\s*</promise>' % re.escape(pr), last_text or '') is not None
        if done or s['iteration'] >= s['max']:
            s['active'] = False; s['ended'] = 'promise' if done else 'max iterations'; _save(s, d)
            return None
        s['iteration'] += 1; _save(s, d)
        return ('TOKEN ZOMBIE loop %d/%d: continue the same task. %s%s' % (s['iteration'], s['max'], s['prompt'],
                ' Output <promise>%s</promise> only when it is truly done.' % pr if pr else ''))
    except Exception:
        return None


def main(argv):
    c, a = (argv[0] if argv else 'status'), argv[1:]
    if c == 'start' and a:
        mx, pr, words, i = DEFAULT_MAX, None, [], 0
        while i < len(a):
            if a[i] == '--max' and i + 1 < len(a):
                mx = int(a[i + 1]); i += 2
            elif a[i] == '--promise' and i + 1 < len(a):
                pr = a[i + 1]; i += 2
            else:
                words.append(a[i]); i += 1
        if mx < 1:
            print('--max must be >= 1'); return 2
        _save({'active': True, 'prompt': ' '.join(words), 'max': mx, 'promise': pr, 'iteration': 0, 'started': int(time.time())})
        print('loop armed: max %d, promise %s (needs the Stop hook snippet, docs/HOOK-SNIPPETS.md)' % (mx, pr or 'none'))
    elif c == 'status':
        s = _load()
        print('no loop' if not s else '%s %d/%d promise=%s %s' % ('active' if s['active'] else 'ended', s['iteration'], s['max'], s['promise'], s.get('ended', '')))
    elif c == 'cancel':
        s = _load()
        if s:
            s['active'] = False; s['ended'] = 'cancelled'; _save(s)
        print('cancelled')
    else:
        print('usage: tz ralph start "PROMPT" [--max N] [--promise TEXT] | status | cancel'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
