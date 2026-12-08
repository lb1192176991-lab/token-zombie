#!/usr/bin/env python3
"""`tz level [lite|normal|strict]` and `tz delegate`: rules text only, no hook, no network (stdlib).
Intensity levels for the write-less rules, idea from ponytail (MIT, see NOTICE; wording is our own). Setting is stored with
tz choice (key writeless_level, default normal). `text()` is what a SessionStart hook may append (see docs/HOOK-SNIPPETS.md).
`tz delegate` prints the model-delegation rule (skill: skills/tz-delegate)."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzchoice

KEY = 'writeless_level'
LEVELS = {
    'lite': 'Write-less (lite): reuse existing code before writing new; no unasked features; no dead code.',
    'normal': 'Write-less: no dead code, unused imports, speculative helpers or comments that restate code; prefer deleting to '
              'adding; no unasked features, options or abstractions; touch only what the task needs.',
    'strict': 'Write-less (strict): before any new code, search the repo and stdlib; one-line answer if one line works; no new '
              'file, class, option or dependency unless the task cannot be done without it; delete before adding; show changed '
              'lines only; every risky branch gets one test; mark each deliberate shortcut as `shortcut: <limit>, <upgrade when>`.',
}
DELEGATE = ('Delegation: the top model (Opus) decides and plans; Sonnet executes the plan; Haiku takes repeated or bulk work '
            '(search, read, rename, format, log scans); consult the advisor only for a hard step (design choice between approaches, '
            'same error twice, before declaring a big task done). Every delegated brief names files, goal and done-check. '
            'The planner checks results; never hand a security or irreversible decision to a cheaper model.')


def level():
    v = tzchoice.get(KEY)
    return v if v in LEVELS else 'normal'


def text(lv=None):
    return LEVELS[lv if lv in LEVELS else level()]


def main(argv):
    c = argv[0] if argv else 'show'
    if c == 'delegate':
        print(DELEGATE)
    elif c in LEVELS:
        print('level %s' % c if tzchoice.answer(KEY, c) else 'not saved')
    elif c == 'show':
        print('level: %s\n%s' % (level(), text()))
    elif c == 'text':
        print(text(argv[1] if len(argv) > 1 else None))
    else:
        print('usage: tz level [lite|normal|strict|show|text [LEVEL]]   |   tz delegate'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
