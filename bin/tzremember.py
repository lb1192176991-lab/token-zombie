#!/usr/bin/env python3
# tz remember / recall: one saved note per key, searched later. Notes are Markdown under handoffs/memory/ and indexed by
# tzmemsearch, so nothing is added to startup context. Shared API for other parts: remember(key, text, tags) and recall(query, k).
# Single memory store (2026-12-08): handoff facts (tzhandoff --remember / task-wrap), transcript captures (tz do remember) and
# compound learnings pointers are written here. Old stores stay readable (read old, write new): handoffs/MASTER.md facts,
# handoffs/capture/*.md, docs/solutions/*.md (tzcompound) and learned failure facts (tzfacts) are searched by recall().
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import argparse, hashlib, glob, json, os, re, sys, time

import tzmemsearch
import tzobs


def memory_dir(root):
    return os.path.join(os.path.realpath(root), 'handoffs', 'memory')


def _slug(key):
    return re.sub(r'[^a-z0-9]+', '-', str(key).lower()).strip('-')[:80]


def remember(key, text, tags=(), root=None):
    """Save or replace the note for KEY and index it; returns {'ok', 'path'} or {'ok': False, 'reason'}."""
    slug = _slug(key)
    body = tzobs.redact(str(text or '')).strip()
    if not slug or not body:
        return {'ok': False, 'reason': 'key and text are required'}
    d = memory_dir(root or os.getcwd())
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, slug + '.md')
    tag_line = ' '.join(sorted({re.sub(r'\s+', '-', t.strip()) for t in tags if t and t.strip()}))
    with open(path, 'w', encoding='utf-8') as f:
        # WHY: no heading and body before tags, so the search snippet is the note text, not a heading
        f.write(f'{body}\n\ntags: {tag_line}\n')
    r = tzmemsearch.index([path], force=True)
    if r['failed']:
        return {'ok': False, 'reason': '; '.join(r['failed'])}
    return {'ok': True, 'path': path}


def recall(query, k=5, root=None):
    """Top-k notes of this project's memory for QUERY, best first; [] when none match. Old stores fill the rest."""
    root = root or os.getcwd()
    hits = tzmemsearch.search(query, k=k, prefix=memory_dir(root))
    if len(hits) < k:
        seen = {h['source'] for h in hits}
        hits += [h for h in legacy(query, root) if h['source'] not in seen][:k - len(hits)]
    return hits


def _terms(t):
    return set(re.findall(r'[a-z0-9]{3,}', t.lower()))


def legacy(query, root):
    """Read-only scan of the old stores: [dict(source, score, snippet)] best first (term overlap)."""
    q, out = _terms(query), []
    if not q:
        return []
    root = os.path.realpath(root)
    h = os.path.join(root, 'handoffs')
    units = [(os.path.join(h, 'MASTER.md'), l[2:]) for l in _lines(os.path.join(h, 'MASTER.md')) if l.startswith('- ')]
    for f in sorted(glob.glob(os.path.join(h, 'capture', '*.md'))) + sorted(glob.glob(os.path.join(root, 'docs', 'solutions', '**', '*.md'), recursive=True)):
        units.append((f, ' '.join(_lines(f))[:4000]))
    try:  # learned failure facts (tzfacts state, outside the repo)
        import tzfacts
        st = tzfacts.load(root)
        units += [(tzfacts.state_path(root), tzfacts.claim(x)) for x in st.get('facts', {}).values() if tzfacts.claim(x)]
    except Exception:
        pass
    for src, text in units:
        n = len(q & _terms(text))
        if n:
            out.append({'source': src, 'score': round(n / len(q), 4), 'snippet': ' '.join(text.split())[:160], 'legacy': True})
    return sorted(out, key=lambda x: -x['score'])


def _lines(p):
    try:
        with open(p, encoding='utf-8', errors='ignore') as f:
            return f.read(200000).splitlines()
    except OSError:
        return []


def _tail(p, nbytes=65536):
    """Lines of the last NBYTES of P (a long old MASTER.md is never decoded whole)."""
    try:
        with open(p, 'rb') as f:
            f.seek(0, 2); sz = f.tell(); f.seek(max(0, sz - nbytes)); raw = f.read()
    except OSError:
        return []
    lines = raw.decode('utf-8', 'ignore').splitlines()
    return lines[1:] if sz > nbytes else lines


def fact(root, text, tags=('fact', 'handoff')):
    """Save one stable project fact (handoff --remember, task-wrap decisions). False if it is already stored (new or old store)."""
    text = ' '.join(str(text or '').split())[:300]
    if not text:
        return False
    if any(l[2:] == text or l[13:] == text for l in _lines(os.path.join(os.path.realpath(root), 'handoffs', 'MASTER.md'))):
        return False  # already in the old store
    key = 'fact ' + ' '.join(re.findall(r'[a-z0-9]+', text.lower())[:6]) + ' ' + hashlib.sha1(text.encode()).hexdigest()[:6]
    if os.path.isfile(os.path.join(memory_dir(root), _slug(key) + '.md')):
        return False
    return remember(key, text, tags, root=root).get('ok', False)


def facts(root, n=8):
    """Newest N stable facts as '- YYYY-MM-DD text' lines: old MASTER.md lines, then fact notes (by time)."""
    old = [l for l in _tail(os.path.join(os.path.realpath(root), 'handoffs', 'MASTER.md')) if l.startswith('- ')]
    new = []
    for p in glob.glob(os.path.join(memory_dir(root), 'fact-*.md')):
        body = _lines(p)
        if body and any(l.startswith('tags:') and 'fact' in l.split() for l in body):
            new.append((os.path.getmtime(p), '- %s %s' % (time.strftime('%Y-%m-%d', time.localtime(os.path.getmtime(p))), body[0])))
    return (old + [l for _, l in sorted(new)])[-n:] if n else []


def main(argv):
    p = argparse.ArgumentParser(prog='tz note')
    sub = p.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('remember', help='save or replace a note: note remember KEY TEXT [--tag T]...')
    r.add_argument('key'); r.add_argument('text'); r.add_argument('--tag', action='append', default=[])
    c = sub.add_parser('recall', help='search saved notes: note recall QUERY [-k N] [--json]')
    c.add_argument('query'); c.add_argument('-k', type=int, default=5); c.add_argument('--json', action='store_true')
    a = p.parse_args(argv)
    if a.cmd == 'remember':
        out = remember(a.key, a.text, a.tag)
        print(json.dumps(out) if out['ok'] else f"remember failed: {out['reason']}")
        return 0 if out['ok'] else 1
    hits = recall(a.query, a.k)
    if a.json:
        print(json.dumps(hits, indent=1))
    for h in hits:
        if not a.json:
            print(f"{h['score']}  {os.path.basename(h['source'])}  {h['snippet']}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
