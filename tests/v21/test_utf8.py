# Windows UTF-8 regressions: text open() must name its encoding (Windows default is the code page, e.g. cp1252),
# and a script run directly must print non-ASCII to a pipe without UnicodeEncodeError.
import ast, glob, os, subprocess, sys, tempfile
from harness import ok, done, Z

B = os.path.join(Z, 'bin')
scripts = sorted(glob.glob(os.path.join(B, '*.py'))) + [os.path.join(B, 'tz')]
bare, noimp = [], []
for f in scripts:
    t = ast.parse(open(f, encoding='utf-8').read())
    for x in ast.walk(t):
        if isinstance(x, ast.Call) and getattr(x.func, 'id', None) == 'open':
            m = x.args[1] if len(x.args) > 1 else next((k.value for k in x.keywords if k.arg == 'mode'), None)
            mode = m.value if isinstance(m, ast.Constant) else 'r'
            if 'b' not in str(mode) and not any(k.arg in ('encoding', None) for k in x.keywords) and len(x.args) < 4:
                bare.append('%s:%d' % (os.path.basename(f), x.lineno))
    if not f.endswith('tzutf8.py') and not any(isinstance(n, ast.Import) and any(a.name == 'tzutf8' for a in n.names) for n in t.body):
        noimp.append(os.path.basename(f))
ok('every text open() in bin names its encoding: %s' % bare[:5], not bare)
ok('every bin script imports tzutf8 at top level: %s' % noimp[:5], not noimp)

# Simulated native Windows pipe: os.name 'nt', ASCII-only locale, UTF-8 mode off.
d = tempfile.mkdtemp()
code = ("import os,sys,runpy; os.name='nt'; sys.path.insert(0, sys.argv[1]); sys.argv=['x','append',sys.argv[2],'caf\\u00e9 \\u2192 ok'];"
        "runpy.run_path(os.path.join(sys.path[0],'tzlogchain.py'), run_name='__main__')")
r = subprocess.run([sys.executable, '-X', 'utf8=0', '-c', code, B, os.path.join(d, 'c.log')], capture_output=True,
                   env=dict(os.environ, LC_ALL='C', LANG='C', PYTHONIOENCODING='', PYTHONUTF8='0'))
ok('direct run on a code-page pipe prints non-ASCII (exit %s, %s)' % (r.returncode, r.stderr[-120:]),
   r.returncode == 0 and 'café → ok' in r.stdout.decode('utf-8', 'replace'))
done()
