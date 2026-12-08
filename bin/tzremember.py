#!/usr/bin/env python3
# tz remember / recall: one saved note per key, searched later. Notes are Markdown under handoffs/memory/ and indexed by
# tzmemsearch, so nothing is added to startup context. Shared API for other parts: remember(key, text, tags) and recall(query, k).
import argparse, json, os, re, sys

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
    """Top-k notes of this project's memory for QUERY, best first; [] when none match."""
    prefix = memory_dir(root or os.getcwd())
    return tzmemsearch.search(query, k=k, prefix=prefix)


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
