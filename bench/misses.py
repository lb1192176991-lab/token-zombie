#!/usr/bin/env python3
"""Which error lines each TZ path hides, on the public corpus. In-process, temp HOME, no network, no model.
Usage: python3 bench/misses.py   (prints per path: oracle lines, hidden, hidden after removing the known false positive)"""
import collections, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ['HOME'] = tempfile.mkdtemp(prefix='tzmiss-')  # before tzout is imported: its recall store lives under HOME
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'bin')]
import make_corpus, run, tzlogc, tzout  # noqa: E402

FALSE_POS = '-Wno-error='  # a compiler flag that names "error"; not an error line


def main():
    corpus = os.path.join(os.environ['HOME'], 'corpus')
    make_corpus.main(corpus)
    paths = {'logc': lambda t: (tzlogc.compress(t) or {}).get('text'),
             'posttool_bash': lambda t: (tzout.cut(t, tzout.OTHER_MAX, False) or [None])[0]}
    for name, fn in paths.items():
        total = hidden = fp_total = fp_hidden = 0
        top = collections.Counter()
        for f in sorted(os.listdir(os.path.join(corpus, 'logs'))):
            text = open(os.path.join(corpus, 'logs', f), encoding='utf-8', newline='').read()
            seen = fn(text) or text
            for e in run.errors(text):
                fp = FALSE_POS in e
                total += 1; fp_total += fp
                if e not in seen:
                    hidden += 1; fp_hidden += fp
                    if not fp:
                        top[e] += 1
        real = total - fp_total
        print(f'{name:14} oracle lines {total}, hidden {hidden}; without false positive: {real - (hidden - fp_hidden)}/{real} kept '
              f'({100 * (real - (hidden - fp_hidden)) / real:.2f}%)')
        for e, n in top.most_common(5):
            print(f'    hidden {n:3}x  {e}')


if __name__ == '__main__':
    main()
