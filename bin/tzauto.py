#!/usr/bin/env python3
"""UserPromptSubmit automations (own code, stdlib only, no network, no model call):
  url_queue: a prompt with >= 5 URLs -> every URL saved to <cwd>/handoffs/urlq-<time>.md as a table, sorted by product
             (keywords from PRODUCT-MAP.md); unmatched go to 'unsorted', none dropped. GitHub repos get a licence-check TODO.
  product_router: cwd inside a product folder listed in PRODUCT-MAP.md -> one line naming its 'read first' file.
Both return a short context line or ''. Never raise."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, re, time

URL = re.compile(r'https?://[^\s<>"\')\]]+')
MAPS = ('handoffs/PRODUCT-MAP.md', '~/handoffs/PRODUCT-MAP.md')


def _map(cwd):
    for m in MAPS:
        p = os.path.expanduser(m) if m.startswith('~') else os.path.join(cwd, m)
        if os.path.isfile(p):
            rows = []
            for line in open(p, encoding='utf-8', errors='replace'):
                c = [x.strip() for x in line.strip().strip('|').split('|')]
                if line.startswith('|') and len(c) >= 4 and c[0] not in ('Product', '---') and not set(c[0]) <= set('-: '):
                    rows.append(c)
            return rows
    return []


def _keys(row):
    name = re.sub(r'\(.*?\)', '', row[0])
    words = [w.lower() for w in re.findall(r'[A-Za-z][A-Za-z0-9]{2,}', name)]
    folder = os.path.basename(row[1].split(',')[0].split()[0].rstrip('/')).lower() if row[1] else ''
    return {w for w in words + [folder] if w and w not in ('core', 'the', 'and')}


def classify(url, rows):
    low = url.lower()
    best, n = 'unsorted', 0
    for r in rows:
        for k in _keys(r):
            if k in low and len(k) > n:
                best, n = r[0], len(k)
    return best


def _choices(urls, rows):
    """Ask in chat (tzchoice) only when TZ cannot decide: one unsorted host, one unclear GitHub repo. Answers are remembered."""
    try:
        import tzchoice
        out = ''
        names = [r[0] for r in rows][:3]
        for u in urls:
            if classify(u, rows) == 'unsorted' and 'github.com' not in u:
                host = re.sub(r'^https?://(www\.)?', '', u).split('/')[0]
                q = tzchoice.ask('product:' + host, 'Which product does %s belong to?' % host, names + ['Skip (unsorted)'], 'Skip (unsorted)', 'Product')
                if q:
                    out += '\n' + q
                    break
        for u in urls:
            m = re.match(r'https?://github\.com/([^/\s]+/[^/\s#?]+)', u)
            if m:
                q = tzchoice.ask('licence:' + m.group(1), 'Licence bucket for %s (check gh api repos/%s/license first)?' % (m.group(1), m.group(1)),
                                 ['Copy (MIT/Apache/BSD + NOTICE)', 'Clean-room (BUSL/Elastic/AGPL/none)', 'Skip'], 'Skip', 'Licence')
                if q:
                    out += '\n' + q
                    break
        return out
    except Exception:
        return ''


def url_queue(data, min_urls=5, now=None):
    try:
        prompt = data.get('prompt') or ''
        urls = list(dict.fromkeys(URL.findall(prompt)))
        if len(urls) < min_urls:
            return ''
        cwd = data.get('cwd') or os.getcwd()
        rows = _map(cwd)
        d = os.path.join(cwd, 'handoffs')
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, 'urlq-%s.md' % time.strftime('%Y%m%d-%H%M%S', time.localtime(now or time.time())))
        out = ['| # | url | product | check |', '|---|---|---|---|']
        for i, u in enumerate(urls, 1):
            gh = re.match(r'https?://github\.com/([^/\s]+/[^/\s#?]+)', u)
            out.append('| %d | %s | %s | %s |' % (i, u, classify(u, rows), ('licence: gh api repos/%s/license' % gh.group(1)) if gh else ''))
        open(p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
        asks = _choices(urls, rows)
        return ('TOKEN ZOMBIE url_queue: %d URLs saved to %s (sorted by product; unmatched = unsorted). '
                'Cover every row or say which you skipped. Turn off: TZ_FEAT_URL_QUEUE=0.' % (len(urls), p)) + asks
    except Exception:
        return ''


def product_router(data):
    try:
        cwd = os.path.realpath(data.get('cwd') or os.getcwd())
        for r in _map(cwd):
            for f in re.findall(r'~?/[^\s,;)]+', r[1]):
                f = os.path.realpath(os.path.expanduser(f))
                if cwd == f or cwd.startswith(f + os.sep):
                    return 'TOKEN ZOMBIE product: %s. Read first: %s' % (r[0], r[3]) if len(r) > 3 and r[3] else ''
        return ''
    except Exception:
        return ''


DECISION = re.compile(r"\b(yes|approve[ds]?|go ahead|do it|confirm(ed)?|don'?t|do not|no paid|never|stop|skip|use \w+ instead)\b", re.I)


def capture_decisions(data, now=None, tail=300_000):
    """Stop: append the owner's short decision/approval lines of this turn to <cwd>/handoffs/YYYY-MM-DD.md (<= 30 lines/day).
    Reads only the transcript tail; owner turns only (never tool output or assistant text); lines > 240 chars are cut. Returns count."""
    try:
        import json
        tp = data.get('transcript_path') or ''
        if not tp or not os.path.isfile(tp):
            return 0
        size = os.path.getsize(tp)
        with open(tp, 'rb') as fh:
            fh.seek(max(0, size - tail))
            lines = fh.read().decode('utf-8', 'replace').split('\n')
        last = ''
        for l in lines:
            try:
                e = json.loads(l)
            except Exception:
                continue
            if e.get('type') != 'user' or e.get('isSidechain'):
                continue
            c = (e.get('message') or {}).get('content')
            if isinstance(c, list):
                c = ' '.join(x.get('text', '') for x in c if isinstance(x, dict) and x.get('type') == 'text')
            if isinstance(c, str) and c.strip() and not c.startswith('<'):
                last = c.strip()
        if not last or len(last) > 400 or not DECISION.search(last):
            return 0
        d = os.path.join(data.get('cwd') or os.getcwd(), 'handoffs'); os.makedirs(d, exist_ok=True)
        day = time.strftime('%Y-%m-%d', time.localtime(now or time.time()))
        p = os.path.join(d, day + '.md')
        old = open(p, encoding='utf-8').read() if os.path.isfile(p) else ''
        row = '- owner: ' + ' '.join(last.split())[:240]
        if row in old or old.count('\n- owner:') >= 30:
            return 0
        open(p, 'a', encoding='utf-8').write(('' if old.endswith('\n') or not old else '\n') + row + '\n')
        return 1
    except Exception:
        return 0
