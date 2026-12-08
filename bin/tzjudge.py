#!/usr/bin/env python3
"""tz do judge [--yes]: second-vendor review of the uncommitted diff by Codex (read-only sandbox), so one model does not check itself.
Without --yes it only prints what would be sent. Sends the diff to OpenAI through your Codex login and uses its usage."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROMPT = ("You are a strict code reviewer. Review ONLY this diff. List real bugs, broken edge cases and risky changes, ranked, "
          "each with file:line and why. If it looks fine say 'no blocking findings'. Do not edit files.\n\n")


def main(a):
    diff = subprocess.run(['git', '-C', ROOT, 'diff', 'HEAD'], capture_output=True, text=True).stdout
    if not diff.strip():
        print('nothing to judge: no uncommitted changes')
        return 2
    if '--yes' not in a:
        print(f'Would send {len(diff)} chars of diff to Codex (read-only). Re-run with --yes to do it.')
        return 0
    exe = shutil.which('codex')
    if not exe:
        print('codex CLI not found', file=sys.stderr)
        return 3
    return subprocess.call([exe, 'exec', '--sandbox', 'read-only', '-C', ROOT, PROMPT + diff[:60000]])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
