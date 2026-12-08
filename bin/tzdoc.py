#!/usr/bin/env python3
"""tz doc QUERY...: offline doc lookup over this project's own Markdown (README*, docs/, *.md at top level) and any
`node_modules/*/README.md` are NOT read. Indexes (incremental) then prints the top 3 hits via tz memsearch; `tz memsearch expand ID`
shows a whole section. No network, no key, no third party sees the query. Own code over bin/tzmemsearch.py."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import glob, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main(argv):
    if not argv:
        print('usage: tz doc QUERY...   (searches README*, docs/, top-level *.md of the current folder, offline)')
        return 2
    import tzmemsearch
    paths = [p for p in glob.glob('README*') + glob.glob('*.md') + ['docs'] if os.path.exists(p)]
    paths = sorted(set(paths))
    if not paths:
        print('no Markdown docs here (README*, *.md, docs/)')
        return 1
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        tzmemsearch.main(['index'] + paths)
    return tzmemsearch.main(['search'] + argv) or 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
