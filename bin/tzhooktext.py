#!/usr/bin/env python3
"""tz hooktext: measure the text TZ hooks inject into the model context (free, local replay).

Reads ~/.claude/projects/*/*.jsonl, finds hook_additional_context attachments, keeps the
TOKEN ZOMBIE parts and sums them (chars/4 = tokens, MEASURED on recorded text) by hook event
and notice kind. `--after` also replays each session's injected text through tzslim.slim (the
same filter the live hooks now run at emit time) and reports what would still be injected.
Usage: tz hooktext [--days N] [--after] [--top N] [--json]
"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import glob, json, os, re, sys, time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def kind(seg):
    s = re.sub(r'\d+', '#', seg[len('TOKEN ZOMBIE'):].strip())
    s = re.sub(r'^\([^)]*\)', '', s).lstrip(' :')
    s = re.split(r'[.;(]', s)[0]
    return 'TZ ' + ' '.join(s.split()[:6])[:60]


def tz_parts(text):
    """TOKEN ZOMBIE notices of one injected text (same split as the live slimmer), body lines included."""
    import tzslim
    return tzslim.notices(text or '')[1]


def events(path):
    try:
        f = open(path, errors='replace', encoding='utf-8')
    except OSError:
        return
    with f:
        for l in f:
            if 'hook_additional_context' not in l or 'TOKEN ZOMBIE' not in l:
                continue
            try:
                d = json.loads(l)
            except ValueError:
                continue
            a = d.get('attachment') or {}
            if a.get('type') != 'hook_additional_context':
                continue
            c = a.get('content')
            text = '\n'.join(c) if isinstance(c, list) else str(c or '')
            yield a.get('hookEvent') or '?', text


def main(argv):
    days = 14
    if '--days' in argv:
        days = float(argv[argv.index('--days') + 1])
    top = int(argv[argv.index('--top') + 1]) if '--top' in argv else 25
    after = '--after' in argv
    cut = time.time() - days * 86400
    files = [p for p in glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')) if os.path.getmtime(p) >= cut]
    by_ev = defaultdict(lambda: [0, 0, 0])  # event -> [count, chars before, chars after]
    by_kind = defaultdict(lambda: [0, 0, 0])
    slim = None
    if after:
        import tzslim
        slim = tzslim
    for p in files:
        st = {} if slim else None
        for ev, text in events(p):
            parts = tz_parts(text)
            if not parts:
                continue
            kept = slim.slim(ev, '\n'.join(parts), st) if slim else '\n'.join(parts)
            kept_parts = tz_parts(kept)
            for seg in parts:
                k = kind(seg)
                by_kind[k][0] += 1
                by_kind[k][1] += len(seg)
            for seg in kept_parts:
                by_kind[kind(seg)][2] += len(seg)
            by_ev[ev][0] += 1
            by_ev[ev][1] += sum(len(s) for s in parts)
            by_ev[ev][2] += sum(len(s) for s in kept_parts)
    tb = sum(v[1] for v in by_ev.values()) // 4
    ta = sum(v[2] for v in by_ev.values()) // 4
    if '--json' in argv:
        print(json.dumps({'files': len(files), 'days': days, 'before_tokens': tb, 'after_tokens': ta if after else None,
                          'by_event': {k: v for k, v in by_ev.items()}}))
        return 0
    print('tz hooktext: %d transcripts, last %g days, tokens = chars/4 (MEASURED, single pass)' % (len(files), days))
    print('%-22s %7s %10s%s' % ('event', 'count', 'before', ' %10s' % 'after' if after else ''))
    for k, v in sorted(by_ev.items(), key=lambda x: -x[1][1]):
        print('%-22s %7d %10d%s' % (k, v[0], v[1] // 4, ' %10d' % (v[2] // 4) if after else ''))
    print('%-22s %7s %10d%s' % ('TOTAL', '', tb, ' %10d' % ta if after else ''))
    print('\ntop notice kinds:')
    for k, v in sorted(by_kind.items(), key=lambda x: -x[1][1])[:top]:
        print('%6d %9d%s  %s' % (v[0], v[1] // 4, ' %9d' % (v[2] // 4) if after else '', k))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
