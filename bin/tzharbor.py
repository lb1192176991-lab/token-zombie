#!/usr/bin/env python3
# `tz bench harbor [--dataset NAME] [--n N]`: prints (or, with --run, runs) the Harbor/Terminal-Bench command for a tz agent vs plain claude A/B.
# Nothing is installed or downloaded; if harbor is missing it says how. Result numbers come only from Harbor itself (never invented here).
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import shutil, subprocess, sys


def main(argv):
    op = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    ds, n, m = op('--dataset', 'terminal-bench@2.0'), op('--n', '5'), op('--model', 'sonnet')  # alias: new releases picked up
    cmds = ['harbor run -d %s -a claude-code -m %s -n %s   # control' % (ds, m, n),
            'CLAUDE_CONFIG_DIR=~/tzab/treatment harbor run -d %s -a claude-code -m %s -n %s   # treatment (tz installed)' % (ds, m, n)]
    if not shutil.which('harbor'):
        print('harbor not installed (nothing downloaded). Install: pipx install harbor-framework  (or uv tool install harbor). Then:')
        print('\n'.join('  ' + c for c in cmds)); return 1
    if '--run' in argv:
        return max(subprocess.call(c.split('   #')[0], shell=True) for c in cmds)
    print('\n'.join(cmds)); return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
