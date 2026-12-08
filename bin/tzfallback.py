#!/usr/bin/env python3
# Limit fallback: when the Claude plan limit is near, hand the task to a CLI the user already has (codex, then opencode).
# Local only: looks up PATH and runs the chosen CLI with argv (no shell). No provider API, no key, no new dependency.
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, shlex, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzroute, tzworkers
ORDER = ['codex', 'opencode']  # first installed wins
NEAR = ('warn', 'stop')        # limit states from tzroute.limit_state / tzusage.state


def plan(prompt, state=None, pct=None, which=shutil.which):
    """{'action': 'continue'|'handoff', 'worker', 'reason'}. state/pct None -> read the statusline limit reading."""
    if state is None:
        pct, state, _ = tzroute.limit_state()
    if state not in NEAR:
        return {'action': 'continue', 'worker': None, 'reason': f'plan limit {state} ({pct}%): no handoff needed'}
    for w in ORDER:
        if which(w):
            return {'action': 'handoff', 'worker': w, 'reason': f'plan limit {state} ({pct}%): {w} is installed, hand the task over'}
    return {'action': 'continue', 'worker': None, 'reason': f'plan limit {state} ({pct}%) and no fallback CLI on PATH ({", ".join(ORDER)}): '
                                                             'finish the step, tz checkpoint, resume after the reset'}


def run(worker, prompt, cwd=None, timeout=900):
    """Run one local CLI non-interactively. Returns (text, error). Registry command first, else tzworkers.KNOWN."""
    cmd = (tzworkers.load().get(worker) or {}).get('cmd') or tzworkers.KNOWN.get(worker)
    if not cmd:
        return '', f'no command known for {worker}'
    argv = [a.replace('{prompt}', prompt) for a in shlex.split(cmd)]
    try:
        r = tzworkers.run_pg(argv, cwd, timeout)
    except OSError as e:
        return '', f'{type(e).__name__}: {e}'
    return r.stdout.strip(), None if r.returncode == 0 else f'exit {r.returncode}: {r.stderr[-200:]}'


def main(argv):
    run_it = '--run' in argv
    words = [a for a in argv if a != '--run']
    if '--help' in argv or '-h' in argv:
        print('usage: tz fallback [--run] TASK   near the usage limit: hand off to codex/opencode on PATH (no API)'); return 0
    if not words:
        print(__doc__ or 'usage: tz fallback [--run] TASK'); return 2
    prompt = ' '.join(words)
    p = plan(prompt)
    print(f"fallback: {p['action']}" + (f" -> {p['worker']}" if p['worker'] else '') + f"\n  why: {p['reason']}")
    if run_it and p['action'] == 'handoff':
        text, err = run(p['worker'], prompt)
        print(text if not err else f'error: {err}')
        return 1 if err else 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
