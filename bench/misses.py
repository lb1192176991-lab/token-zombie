#!/usr/bin/env python3
"""Which error lines each TZ path hides, on the public corpus. In-process, temp HOME, no network, no model.
Usage: python3 bench/misses.py   (prints per path: error lines kept, per occurrence and distinct; oracle and false-positive rule from run.py)"""
import collections, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ['HOME'] = tempfile.mkdtemp(prefix='tzmiss-')  # before tzout is imported: its recall store lives under HOME
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'bin')]
import make_corpus, run, tzlogc, tzout  # noqa: E402

def main():
    corpus = os.path.join(os.environ['HOME'], 'corpus')
    make_corpus.main(corpus)
    paths = {'logc': lambda t: (tzlogc.compress(t) or {}).get('text'),
             'posttool_bash': lambda t: (tzout.cut(t, tzout.OTHER_MAX, False) or [None])[0]}
    for name, fn in paths.items():
        total = kept = occ = occ_kept = 0
        top = collections.Counter()
        for f in sorted(os.listdir(os.path.join(corpus, 'logs'))):
            text = open(os.path.join(corpus, 'logs', f), encoding='utf-8', newline='').read()
            seen = fn(text) or text
            n, k = run.err_occ_kept(text, seen)
            occ += n; occ_kept += k
            for e in run.errors(text):
                total += 1
                if e in seen:
                    kept += 1
                else:
                    top[e] += 1
        print(f'{name:14} error lines kept {occ_kept}/{occ} ({100 * occ_kept / occ:.2f}%) counting every occurrence; '
              f'distinct per input {kept}/{total} ({100 * kept / total:.2f}%)')
        for e, n in top.most_common(5):
            print(f'    hidden in {n:3} inputs  {e}')

if __name__ == '__main__':
    main()
