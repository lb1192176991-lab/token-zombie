#!/usr/bin/env python3
"""Owner choices in the chat itself (own code, stdlib only). When TZ cannot decide safely it does not guess: a hook adds one
instruction line telling Claude to ask with AskUserQuestion (2-4 options, recommended first, safe default). The answer is
stored so the same question is never asked twice.
  ask(key, question, options, default, header)  -> instruction line, or '' when already answered
  answer(key, value)                            -> remember an answer (Claude runs: tz choice set KEY VALUE)
  get(key)                                      -> remembered value or None
  CLI: tz choice list | get KEY | set KEY VALUE | forget KEY
File: ~/.claude/token-zombie/choices.json (or $TZ_HOME). Never raises."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, sys, time


def _path():
    base = os.environ.get('TZ_HOME') or os.path.join(os.path.expanduser('~'), '.claude', 'token-zombie')
    return os.path.join(base, 'choices.json')


def _load():
    try:
        d = json.load(open(_path(), encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def get(key):
    return (_load().get(key) or {}).get('value')


def answer(key, value):
    try:
        d = _load()
        d[key] = {'value': value, 'at': int(time.time())}
        os.makedirs(os.path.dirname(_path()), exist_ok=True)
        json.dump(d, open(_path(), 'w', encoding='utf-8'), indent=1)
        return True
    except Exception:
        return False


def forget(key):
    d = _load()
    if key in d:
        del d[key]
        json.dump(d, open(_path(), 'w', encoding='utf-8'), indent=1)


def ask(key, question, options, default=None, header='Choice'):
    """One instruction line for Claude, or '' when this key was answered before. options: 2-4 labels, recommended first."""
    try:
        if get(key) is not None or not 2 <= len(options) <= 4:
            return ''
        opts = '; '.join('%d) %s' % (i, o) for i, o in enumerate(options, 1))
        return ('TOKEN ZOMBIE choice [%s]: ask the owner in chat with AskUserQuestion (header "%s", options: %s; recommended first). '
                'Question: %s Safe default if no answer: %s. After the answer run: tz choice set %s "<chosen>". '
                'If AskUserQuestion is unavailable, ask as a numbered one-line prompt.'
                % (key, header[:12], opts, question, default or options[-1], key))
    except Exception:
        return ''


def main(argv):
    c = argv[0] if argv else 'list'
    if c == 'list':
        for k, v in _load().items():
            print('%s = %s' % (k, v.get('value')))
    elif c == 'get' and len(argv) > 1:
        v = get(argv[1]); print('' if v is None else v)
    elif c == 'set' and len(argv) > 2:
        print('saved' if answer(argv[1], ' '.join(argv[2:])) else 'not saved')
    elif c == 'forget' and len(argv) > 1:
        forget(argv[1]); print('forgotten')
    else:
        print('usage: tz choice list | get KEY | set KEY VALUE | forget KEY'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
