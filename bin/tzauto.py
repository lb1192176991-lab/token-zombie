#!/usr/bin/env python3
"""UserPromptSubmit automations (own code, stdlib only, no network, no model call):
  url_queue: a prompt with >= 5 URLs -> every URL saved to <cwd>/handoffs/urlq-<time>.md as a table, sorted by product
             (keywords from PRODUCT-MAP.md); unmatched go to 'unsorted', none dropped. GitHub repos get a licence-check TODO.
  product_router: cwd inside a product folder listed in PRODUCT-MAP.md -> one line naming its 'read first' file.
Both return a short context line or ''. Never raise."""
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
        return ('TOKEN ZOMBIE url_queue: %d URLs saved to %s (sorted by product; unmatched = unsorted). '
                'Cover every row or say which you skipped. Turn off: TZ_FEAT_URL_QUEUE=0.' % (len(urls), p))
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
