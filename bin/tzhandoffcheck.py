#!/usr/bin/env python3
"""Handoff size cap + digest (research A8 + B9). Suggestion only; --apply trims the file to the cap and writes a digest line.
Usage: tzhandoffcheck.py FILE [--max-lines 30] [--max-chars 4000] [--apply] | --verify FILE
Digest line: `<!-- tz-digest sha256:<hex> lines:<n> -->` (last line) = sha256 of everything above it. Off: TZ_FEAT_HANDOFFCHECK=0."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import argparse, hashlib, re, sys

TAG = re.compile(r'\n?<!-- tz-digest sha256:([0-9a-f]{64}) lines:(\d+) -->\s*\Z')


def split(text):
    m = TAG.search(text)
    return (text[:m.start()], m.group(1)) if m else (text, None)


def digest(body): return hashlib.sha256(body.encode('utf-8')).hexdigest()


def check(text, max_lines=30, max_chars=4000):
    body, _ = split(text)
    n = len(body.rstrip('\n').split('\n')) if body.strip() else 0
    return {'lines': n, 'chars': len(body), 'too_long': n > max_lines or len(body) > max_chars}


def trim(text, max_lines=30, max_chars=4000):
    body, _ = split(text)
    kept = body.rstrip('\n').split('\n')[:max_lines]
    return '\n'.join(kept)[:max_chars].rstrip() + '\n'


def stamp(body):
    body = body.rstrip('\n') + '\n'
    return body + '<!-- tz-digest sha256:%s lines:%d -->\n' % (digest(body), len(body.rstrip('\n').split('\n')))


def verify(text):
    """-> 'ok' | 'mismatch' | 'no-digest'"""
    body, h = split(text)
    if h is None: return 'no-digest'
    return 'ok' if digest(body.rstrip('\n') + '\n') == h else 'mismatch'


def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument('file'); a.add_argument('--max-lines', type=int, default=30)
    a.add_argument('--max-chars', type=int, default=4000); a.add_argument('--apply', action='store_true'); a.add_argument('--verify', action='store_true')
    a = a.parse_args(argv)
    if __import__('os').environ.get('TZ_FEAT_HANDOFFCHECK') == '0': print('handoffcheck off (TZ_FEAT_HANDOFFCHECK=0)'); return 0
    try: text = open(a.file, encoding='utf-8').read()
    except OSError as e: print('cannot read %s: %s' % (a.file, e)); return 2
    if a.verify:
        r = verify(text); print('digest %s' % r); return 0 if r == 'ok' else 1
    c = check(text, a.max_lines, a.max_chars)
    if not c['too_long']: print('handoff ok (%d lines, %d chars)' % (c['lines'], c['chars'])); return 0
    print('handoff too long, trimmed' if a.apply else 'handoff too long (%d lines, %d chars; cap %d/%d): trim it, or rerun with --apply' % (c['lines'], c['chars'], a.max_lines, a.max_chars))
    if a.apply:
        open(a.file, 'w', encoding='utf-8').write(stamp(trim(text, a.max_lines, a.max_chars)))
    return 1


if __name__ == '__main__': sys.exit(main())
