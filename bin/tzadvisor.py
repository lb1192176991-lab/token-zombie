#!/usr/bin/env python3
# Advisor setup check/apply: main chat Sonnet, advisor Opus (hard steps only), Haiku for Explore subagents.
# check: reads files only. apply --yes: writes only the TZ-MODEL-RULES block into ~/.claude/CLAUDE.md (tzroute.write_rules).
# Cannot change the running chat model (use /model) or Claude Code's own Advisor Tool switch (no verified settings key): reported as manual.
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzroute
HOME = os.path.expanduser('~/.claude')
SETTINGS = os.path.join(HOME, 'settings.json')
CLAUDE_MD = os.path.join(HOME, 'CLAUDE.md')
MOD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'mods', 'tz-subagent-model', 'hooks', 'register.tsx')
BLOCK = '<!-- TZ-MODEL-RULES -->'


def _read(p):
    try:
        return open(p, encoding='utf-8').read()
    except OSError:
        return ''


def check(settings=SETTINGS, mod=MOD, claude_md=CLAUDE_MD):
    """[(item, ok: True|False|None, detail)]. None = not verifiable from files."""
    try:
        model = str(json.loads(_read(settings) or '{}').get('model') or '')
    except ValueError:
        model = ''
    m = _read(mod)
    return [
        ('main model sonnet', 'sonnet' in model.lower(), model or 'not set (default); run /model sonnet'),
        ('Explore subagents on haiku', "'haiku'" in m and 'Explore' in m, mod),
        ('routing rules block', BLOCK in _read(claude_md), claude_md),
        ('advisor opus (hard steps)', None, 'set in Claude Code settings (Advisor Tool); not verifiable from files'),
    ]


def apply(claude_md=CLAUDE_MD, yes=False):
    if not yes:
        return 'dry run: nothing changed. Re-run with --yes to write the TZ-MODEL-RULES block into ' + claude_md
    tzroute.write_rules(claude_md)
    return 'wrote TZ-MODEL-RULES block into ' + claude_md + '. Set the chat model with /model sonnet yourself.'


def main(argv):
    if '--help' in argv or '-h' in argv:
        print('usage: tz advisor check | apply --yes   model-rules setup check/apply (alias: setup)'); return 0
    if argv[:1] == ['apply']:
        print(apply(yes='--yes' in argv)); return 0
    for name, ok, detail in check():
        print(f"{'manual' if ok is None else 'ok' if ok else 'MISSING'}  {name}: {detail}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
