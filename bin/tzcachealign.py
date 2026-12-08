#!/usr/bin/env python3
# Cache-prefix check (Headroom CacheAligner idea, rewritten): finds volatile text (dates, times, UUIDs, run ids, epoch numbers)
# in a startup/instruction file. Such text changes every chat, so anything after it misses the provider prompt cache.
# It only reports; it never rewrites a prompt. Local, no network.
# Usage: tzcachealign.py FILE [FILE...] [--json]     Library: scan(text) -> [{line, kind, text}]
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, re, sys

PATTERNS = [
    ('uuid', re.compile(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', re.I)),
    ('timestamp', re.compile(r'\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?')),
    ('date', re.compile(r'\b(today|current date|current time|date is)\b[^\n]*\d{4}', re.I)),
    ('epoch', re.compile(r'\b1[5-9]\d{8}\b')),
]


def scan(text):
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        for kind, rx in PATTERNS:
            if rx.search(line):
                hits.append({'line': n, 'kind': kind, 'text': line.strip()[:120]})
                break
    return hits


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='tz cachealign')
    ap.add_argument('files', nargs='+'); ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    out = {}
    for f in a.files:
        out[f] = scan(open(f, encoding='utf-8', errors='ignore').read())
    if a.json:
        print(json.dumps(out))
    else:
        for f, hits in out.items():
            print(f'{f}: {len(hits)} volatile line(s) [MEASURED]' + ('' if not hits else ' - move them below the stable text'))
            for h in hits:
                print(f"  {h['line']}: {h['kind']}: {h['text']}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
