#!/usr/bin/env python3
"""`tz gate release`: legal + security release checklist for THIS repo, recorded in handoffs/gate-record.json. Not legal advice.
Code only for now: the first push is exempt. After v1 a release step runs `tz gate release require` and refuses to push without a passing record.
  tz gate release run               auto-check what code can check, mark the rest open, write the record
  tz gate release record ID ok|fail|na [note]   owner/Claude result for one item (ids: tz gate release list)
  tz gate release list | status     items with state | one-line verdict
  tz gate release require           exit 0 only if every item is ok/na (or exempt); for a pre-push step
  tz gate release exempt [reason]   first push exemption (before v1)"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SEC = ['secrets in tracked files', 'secrets in git history', '.env and key files ignored by git', 'dependency vulnerabilities checked', 'dependencies pinned / lock file',
       'dependency licences compatible', 'input validation at every boundary', 'no shell/SQL/command injection', 'no path traversal', 'no eval/unsafe deserialization of input',
       'authentication', 'authorization per action', 'session and token handling', 'password storage hashed', 'TLS only for network calls', 'CORS/CSP/security headers',
       'CSRF and XSS', 'rate limits / abuse', 'file upload limits', 'least privilege for files, tokens, hooks', 'logs hold no secrets or personal data', 'errors leak nothing',
       'telemetry and outside calls disclosed, off by default', 'installers/hooks never run untrusted downloads', 'third-party skills/plugins/MCP scanned', 'data-loss paths and backups', 'release integrity: reviewed, no unreviewed push']
LEGAL = [('LICENSE', 'licence file present', ('LICENSE', 'LICENSE.md', 'LICENCE')), ('NOTICE', 'NOTICE lists copied third-party code and licences', ('NOTICE', 'NOTICE.md', 'THIRD_PARTY_NOTICES.md')),
         ('PRIVACY', 'privacy statement (what is collected, where it goes)', ('PRIVACY.md', 'docs/PRIVACY.md', 'docs/legal/PRIVACY.md')), ('TERMS', 'terms of use / non-commercial terms', ('TERMS.md', 'docs/TERMS.md', 'docs/legal/TERMS.md', 'LICENSE-SUTRA-INTELLIGENCE.md', 'docs/legal/LICENSE-SUTRA-INTELLIGENCE.md'))]
ITEMS = [('S%d' % i, 'security', t) for i, t in enumerate(SEC, 1)] + [('L-' + k, 'legal', t) for k, t, _ in LEGAL]
SECRET = re.compile(r'AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIV' r'ATE KEY-----')


def _root():
    r = subprocess.run(['git', 'rev-parse', '--show-toplevel'], capture_output=True, text=True).stdout.strip()
    return r or os.getcwd()


def _rec(root):
    return os.path.join(root, 'handoffs', 'gate-record.json')


def load(root):
    try:
        return json.load(open(_rec(root), encoding='utf-8'))
    except Exception:
        return {'items': {}}


def save(root, d):
    os.makedirs(os.path.dirname(_rec(root)), exist_ok=True)
    d['at'] = time.strftime('%Y-%m-%d %H:%M')
    json.dump(d, open(_rec(root), 'w', encoding='utf-8'), indent=1)


def auto(root):
    """Only what code can truly decide; everything else stays open. Never marks a security item ok without evidence."""
    out = {}
    files = subprocess.run(['git', 'ls-files'], cwd=root, capture_output=True, text=True).stdout.split()
    hits = []
    for f in files:
        if f.startswith('third_party/') or f.endswith(('.png', '.jpg', '.gif', '.zip', '.mp3', '.wav')):
            continue
        try:
            if SECRET.search(open(os.path.join(root, f), errors='ignore', encoding='utf-8').read(200000)):
                hits.append(f)
        except OSError:
            pass
    out['S1'] = ('fail', 'secret pattern in: ' + ', '.join(hits[:5])) if hits else ('ok', 'no secret pattern in %d tracked files' % len(files))
    gi = open(os.path.join(root, '.gitignore'), encoding='utf-8').read() if os.path.exists(os.path.join(root, '.gitignore')) else ''
    out['S3'] = ('ok', '.gitignore lists .env') if re.search(r'^\.env', gi, re.M) else ('fail', '.gitignore does not list .env')
    for k, _, names in LEGAL:
        found = next((n for n in names if os.path.exists(os.path.join(root, n))), None)
        out['L-' + k] = ('ok', found) if found else ('fail', 'missing: ' + ' or '.join(names))
    return out


def verdict(d):
    it, bad, opn = d.get('items', {}), [], []
    for i, _, _ in ITEMS:
        s = (it.get(i) or {}).get('state', 'open')
        (bad if s == 'fail' else opn if s == 'open' else []).append(i)
    return bad, opn


def main(argv):
    c = argv[0] if argv else 'status'
    root = _root()
    d = load(root)
    if c == 'run':
        for i, (s, n) in auto(root).items():
            d['items'][i] = {'state': s, 'note': n, 'by': 'auto'}
        save(root, d); c = 'status'
    elif c == 'record' and len(argv) >= 3 and argv[2] in ('ok', 'fail', 'na') and argv[1] in [i for i, _, _ in ITEMS]:
        d['items'][argv[1]] = {'state': argv[2], 'note': ' '.join(argv[3:]), 'by': 'manual'}
        save(root, d); c = 'status'
    elif c == 'exempt':
        d['exempt'] = ' '.join(argv[1:]) or 'first push'; save(root, d); print('exempt:', d['exempt']); return 0
    if c == 'list':
        for i, g, t in ITEMS:
            print('%-8s %-8s %-5s %s' % (i, g, (d['items'].get(i) or {}).get('state', 'open'), t))
    elif c in ('status', 'require'):
        bad, opn = verdict(d)
        line = 'gate: %d fail, %d open of %d%s (not legal advice)' % (len(bad), len(opn), len(ITEMS), '; EXEMPT: ' + d['exempt'] if d.get('exempt') else '')
        print(line + ('\nfail: ' + ', '.join(bad) if bad else ''))
        if c == 'require':
            if bad or opn:
                if d.get('exempt'):
                    return 0
                print('REFUSED: release needs a passing gate record: tz gate release run, then tz gate release record ID ok|na for each open item', file=sys.stderr)
                return 1
    else:
        print(__doc__); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
