#!/usr/bin/env python3
"""Two-line status renderer, layout idea from jarrodwatts/claude-hud (MIT, third_party/claude-hud): line 1 model | project | branch, line 2 context bar (green/yellow/red).
Reads Claude Code statusline JSON on stdin; stdlib only; no network, no files written. NOT wired anywhere (hooks/panel.tsx untouched)."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, subprocess, sys


def render(d):
    m = (d.get('model') or {}).get('display_name') or '?'
    cwd = d.get('cwd') or (d.get('workspace') or {}).get('current_dir') or os.getcwd()
    br = ''
    try: br = subprocess.run(['git', '-C', cwd, 'branch', '--show-current'], capture_output=True, text=True, timeout=2).stdout.strip()
    except (OSError, subprocess.SubprocessError): pass
    cw = d.get('context_window') or {}; u = cw.get('current_usage') or {}
    used = sum(u.get(k, 0) or 0 for k in ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens')); size = cw.get('context_window_size') or 0
    l1 = ' | '.join(x for x in (m, os.path.basename(cwd.rstrip('/')), br) if x)
    if not size: return l1
    pct = min(100, used * 100 // size); col = 32 if pct < 70 else 33 if pct < 85 else 31
    return '%s\n\x1b[%dm%s\x1b[0m %d%% (%dk/%dk)' % (l1, col, '█' * (pct // 10) + '░' * (10 - pct // 10), pct, used // 1000, size // 1000)


if __name__ == '__main__':
    try: print(render(json.load(sys.stdin)))
    except ValueError: print('')
