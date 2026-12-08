#!/usr/bin/env python3
"""Update radar (full): REPORTS what changed in watched repos and the Claude Code changelog. Never installs or updates anything.
Usage: tzradar.py run | seed | list | due        (state: $TZ_STATE or ~/.claude/token-zombie)
  run     : check every watched repo with `gh api` (release, pushed_at, latest commit, licence) + changelog; print changes; save state.
            First sight of a repo = baseline, no 'changed'. Licence change to non-permissive = 'STOP COPYING'.
  seed    : write the watch list (radar-watch.json) from the saved notes if missing. Edit it freely; 'decision' is yours.
  due     : exit 0 if the last run is older than 7 days (for an optional weekly schedule), else exit 1.
Env: TZ_GH = gh executable (tests use a fake). Free: only GitHub API reads. Needs `gh auth login` for rate limits."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, re, subprocess, sys, time

PERMISSIVE = {'MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'ISC', 'Unlicense', '0BSD', 'CC0-1.0'}
KEYWORDS = re.compile(r'hook|skill|cache|compact|code mode|codemode', re.I)
CHANGELOG = ('anthropics/claude-code', 'CHANGELOG.md')
WEEK = 7 * 86400
# repo, expected licence, our decision. Names with a URL in the notes are exact; others are best guesses: a 404 is reported as 'not found'.
SEED = [
    ('affaan-m/everything-claude-code', 'MIT', 'ECC: adapt ideas (guess name, verify)'),
    ('JuliusBrussee/caveman', '', 'caveman: terse-reply rules'),
    ('DietrichGebert/ponytail', '', 'ponytail'),
    ('thedotmack/claude-mem', '', 'claude-mem: memory idea, clean-room'),
    ('jarrodwatts/claude-hud', 'MIT', 'claude-hud: status bar ideas'),
    ('OthmanAdi/planning-with-files', '', 'planning-with-files'),
    ('rtk-ai/rtk', 'Apache-2.0', 'RTK: command-output filter (guess name, verify)'),
    ('microsoft/LLMLingua', 'MIT', 'LLMLingua: prompt compression, test first'),
    ('yamadashy/repomix', 'MIT', 'repomix: repo packing'),
    ('microsoft/markitdown', 'MIT', 'markitdown: file to markdown'),
    ('aovestdipaperino/tokensave', '', 'tokensave (guess name, verify)'),
    ('zzet/gortex', '', 'Gortex code graph'),
    ('safishamsi/graphify', '', 'Graphify (guess name, verify)'),
    ('anthropics/single-agent-loop-kit', '', 'single-agent-loop-kit: loop caps'),
    ('google-research/harness2', '', 'harness2'),
    ('cloudflare/security-audit-skill', '', 'security-audit-skill'),
    ('ggml-org/llama.cpp', 'MIT', 'llama.cpp: TEST'),
]


def sdir():
    d = os.environ.get('TZ_STATE') or os.path.expanduser('~/.claude/token-zombie')
    os.makedirs(d, exist_ok=True); return d


def jload(name, default):
    try:
        with open(os.path.join(sdir(), name), encoding='utf-8') as f: return json.load(f)
    except Exception: return default


def jsave(name, d):
    p = os.path.join(sdir(), name)
    with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(d, f, indent=1)
    os.replace(p + '.tmp', p)


def gh(*args):
    """Parsed JSON (or raw text); None on any failure (404, no auth, offline)."""
    try:
        gh = os.environ.get('TZ_GH', 'gh')
        pre = [sys.executable] if os.name == 'nt' and os.path.isfile(gh) and open(gh, 'rb').read(2) == b'#!' else []  # Windows cannot run a #! script
        r = subprocess.run(pre + [gh, 'api'] + list(args), capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired): return None
    if r.returncode: return None
    try: return json.loads(r.stdout)
    except ValueError: return r.stdout


def seed():
    p = os.path.join(sdir(), 'radar-watch.json')
    if os.path.exists(p): return False
    jsave('radar-watch.json', [dict(repo=r, licence=l, decision=d) for r, l, d in SEED]); return True


def snapshot(repo):
    info = gh('repos/' + repo)
    if not isinstance(info, dict): return None
    rel = gh('repos/%s/releases/latest' % repo); com = gh('repos/%s/commits?per_page=1' % repo)
    lic = (info.get('license') or {}).get('spdx_id') or 'NONE'
    c0 = com[0] if isinstance(com, list) and com else {}
    return dict(pushed_at=info.get('pushed_at', ''), licence=lic, release=rel.get('tag_name', '') if isinstance(rel, dict) else '',
                commit=c0.get('sha', '')[:7], commit_msg=c0.get('commit', {}).get('message', '').split('\n')[0][:80])


def compare(repo, old, new):
    out = []
    if old is None:
        if new['licence'] not in PERMISSIVE: out.append('%s: baseline; licence %s is NOT permissive: clean-room only, do not copy' % (repo, new['licence']))
        return out
    if new['release'] and new['release'] != old.get('release'): out.append('%s: new release %s (was %s)' % (repo, new['release'], old.get('release') or 'none'))
    if new['commit'] != old.get('commit'): out.append('%s: new commits, latest %s "%s" (pushed %s)' % (repo, new['commit'], new['commit_msg'], new['pushed_at'][:10]))
    if new['licence'] != old.get('licence'):
        stop = new['licence'] not in PERMISSIVE
        out.append('%s: LICENCE CHANGED %s -> %s%s' % (repo, old.get('licence'), new['licence'], '  ** STOP COPYING: clean-room only **' if stop else ' (still permissive)'))
    return out


def ver_key(v): return tuple(int(x) for x in re.findall(r'\d+', v)[:4])


def changelog(state):
    txt = gh('repos/%s/contents/%s' % CHANGELOG, '-H', 'Accept: application/vnd.github.raw')
    if not isinstance(txt, str): return ['claude-code changelog: could not read (offline or gh not logged in)']
    parts = re.split(r'^## +v?(\d+\.\d+[\w.\-]*)\s*$', txt, flags=re.M)
    vers = [(parts[i], parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
    if not vers: return []
    seen = state.get('changelog_seen')
    state['changelog_seen'] = max((v for v, _ in vers), key=ver_key)
    if not seen: return ['claude-code changelog: baseline at %s' % state['changelog_seen']]
    out = []
    for v, body in sorted(vers, key=lambda x: ver_key(x[0])):
        if ver_key(v) > ver_key(seen):
            hits = [l.strip('-* ').strip()[:110] for l in body.splitlines() if KEYWORDS.search(l)]
            out.append('claude-code %s: %s' % (v, ('; '.join(hits[:4]) if hits else 'no hooks/skills/cache/compact/code-mode items')))
    return out


def run():
    seed()
    watch = jload('radar-watch.json', []); state = jload('radar-state.json', {}); repos = state.setdefault('repos', {}); lines = []
    for w in watch:
        r = w['repo']; new = snapshot(r)
        if new is None: lines.append('%s: not found or unreadable (check the name, or gh login)' % r); continue
        lines += compare(r, repos.get(r), new); repos[r] = new
    lines += changelog(state); state['last_run'] = time.time(); jsave('radar-state.json', state)
    return lines


def main(a):
    c = a[0] if a else 'run'
    if c == 'seed': print('seeded' if seed() else 'watch list exists, left unchanged'); return 0
    if c == 'list':
        for w in jload('radar-watch.json', []): print('%-45s %-12s %s' % (w['repo'], w.get('licence') or '-', w.get('decision', '')))
        return 0
    if c == 'due': return 0 if time.time() - jload('radar-state.json', {}).get('last_run', 0) > WEEK else 1
    if c == 'run':
        L = run(); print('\n'.join(L) if L else 'radar: no changes'); return 0
    print(__doc__); return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
