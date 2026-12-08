#!/usr/bin/env python3
"""tzgraph: project map built ONCE, then refreshed for changed files only (own code, stdlib + tzmap's parsers; no LLM, no network).
Cache: $TZ_HOME/maps/<sha1(root)>.json  {rel: {m: mtime, s: size, d: [defs], i: [imported module basenames]}}.
  tz graph build|refresh      incremental update (stat per file; only changed files are re-parsed); prints changed/total
  tz graph q WORDS...         top files by path + definition-name match, with their importers: a few lines instead of reading files
  tz graph dup NAME...        existing definitions with that name elsewhere (reuse-first check)
SessionStart starts `refresh` detached. Docs/image LLM extraction does not exist here (off by design; Graphify-style LLM passes are not built).
shortcut: imports are matched by file basename, not resolved paths; upgrade to tzmap.deps resolution if wrong importers show up."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import ast, hashlib, json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzmap

EXT = ('.py', '.js', '.ts', '.tsx', '.jsx', '.mjs', '.sh')
MAXF = 6000


def _path(root):
    base = os.environ.get('TZ_HOME') or os.path.join(os.path.expanduser('~'), '.claude', 'token-zombie')
    return os.path.join(base, 'maps', hashlib.sha1(os.path.realpath(root).encode()).hexdigest()[:10] + '.json')


def load(root):
    try:
        return json.load(open(_path(root), encoding='utf-8'))
    except Exception:
        return {}


def _imports(p, s):
    if p.endswith('.py'):
        try:
            out = set()
            for n in ast.walk(ast.parse(s)):
                if isinstance(n, ast.Import):
                    out |= {a.name.split('.')[-1] for a in n.names}
                elif isinstance(n, ast.ImportFrom) and n.module:
                    out.add(n.module.split('.')[-1])
            return sorted(out)
        except Exception:
            return []
    if p.endswith(('.js', '.ts', '.tsx', '.jsx', '.mjs')):
        return sorted({os.path.splitext(os.path.basename(m))[0] for m in re.findall(r'''(?:from|require\()\s*['"](\.[^'"]+)['"]''', s)})
    return []


def refresh(root):
    """-> (changed, total). Re-parses only files whose mtime/size changed; drops deleted files; atomic write."""
    root = os.path.realpath(root)
    old, new, ch = load(root), {}, 0
    for p in tzmap._files(root):
        if not p.endswith(EXT):
            continue
        if len(new) >= MAXF:  # shortcut: huge trees are truncated; raise MAXF when needed
            break
        try:
            st = os.stat(p)
        except OSError:
            continue
        rel, o = tzmap._rel(p, root), old.get(tzmap._rel(p, root))
        if o and o['m'] == int(st.st_mtime) and o['s'] == st.st_size:
            new[rel] = o
            continue
        try:
            s = open(p, encoding='utf-8', errors='ignore').read()
        except OSError:
            continue
        new[rel] = {'m': int(st.st_mtime), 's': st.st_size, 'd': tzmap.defs_methods(p), 'i': _imports(p, s)}
        ch += 1
    if ch or set(old) != set(new):
        fp = _path(root)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(fp))
        with os.fdopen(fd, 'w') as f:
            json.dump(new, f)
        os.replace(tmp, fp)
    return ch + len(set(old) - set(new)), len(new)


def _words(ws):
    return [w.lower() for w in re.findall(r'[A-Za-z][A-Za-z0-9]{2,}', ' '.join(ws))]


def query(root, words, n=8):
    m = load(root) or (refresh(root) and load(root))
    ws = _words(words)
    sc = []
    for rel, e in m.items():
        s = sum(3 for w in ws if w in rel.lower()) + sum(2 for w in ws for d in e['d'] if w in d.lower())
        if s:
            sc.append((-s, rel))
    sc.sort()
    out = []
    for _, rel in sc[:n]:
        base = os.path.splitext(os.path.basename(rel))[0]
        imp = [r for r, e in m.items() if base in e['i'] and r != rel][:4]
        hit = [d for d in m[rel]['d'] if any(w in d.lower() for w in ws)][:5] or m[rel]['d'][:3]
        out.append('%s: %s%s' % (rel, ', '.join(hit), ('  <- ' + ', '.join(imp)) if imp else ''))
    return '\n'.join(out)


def dup(root, names):
    """Reuse-first: for each new name, existing definitions of the same name. -> {name: [files]}"""
    m = load(root) or (refresh(root) and load(root))
    r = {}
    for nm in names:
        f = [rel for rel, e in m.items() if any(d.split('.')[-1] == nm for d in e['d'])]
        if f:
            r[nm] = f
    return r


def start_job(cwd):
    if os.path.exists(os.path.join(cwd, '.git')):
        subprocess.Popen([sys.executable, os.path.abspath(__file__), 'refresh', cwd], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def main(argv):
    c = argv[0] if argv else 'q'
    if c in ('build', 'refresh'):
        t = time.time()
        ch, tot = refresh(argv[1] if len(argv) > 1 else os.getcwd())
        print('map: %d changed, %d files, %d ms' % (ch, tot, (time.time() - t) * 1000))
    elif c == 'q' and len(argv) > 1:
        print(query(os.getcwd(), argv[1:]) or 'no match')
    elif c == 'dup' and len(argv) > 1:
        r = dup(os.getcwd(), argv[1:])
        print('\n'.join('%s already defined in %s' % (k, ', '.join(v)) for k, v in r.items()) or 'no existing definition with these names')
    else:
        print('usage: tz graph build|refresh [DIR] | q WORDS... | dup NAME...'); return 2
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
