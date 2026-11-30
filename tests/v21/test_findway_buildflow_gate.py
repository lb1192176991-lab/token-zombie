# findway, buildflow, gate release: one small end-to-end check.
import os, sys, json, tempfile, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import Z, ok, done
B = os.path.join(Z, 'bin', 'tz')
T = tempfile.mkdtemp()
env = dict(os.environ, TZ_HOME=T)
def tz(*a, cwd=T):
    return subprocess.run([sys.executable, B, *a], cwd=cwd, capture_output=True, text=True, env=env)
o = tz('findway', 'ask', 'deploy', 'no server').stdout
ok('findway asks', 'AskUserQuestion' in o and 'Stop here' in o)
ok('buildflow plan', tz('buildflow', 'plan', '--test', 'true', '--part', 'a:x.py', '--part', 'b:y.py', '--part', 'c:x.py:after=a').returncode == 0)
ok('buildflow groups', 'group 1 (parallel): a, b' in tz('buildflow', 'show').stdout)
ok('buildflow refuses two writers', tz('buildflow', 'plan', '--test', 'true', '--part', 'a:x.py', '--part', 'b:x.py').returncode == 1)
ok('buildflow test blocked until built', tz('buildflow', 'test').returncode == 1)
subprocess.run(['git', 'init', '-q'], cwd=T)
open(os.path.join(T, 'LICENSE'), 'w').write('x'); open(os.path.join(T, '.gitignore'), 'w').write('.env\n')
subprocess.run(['git', 'add', '-A'], cwd=T)
ok('gate run', 'open' in tz('gate', 'release', 'run').stdout)
ok('gate refuses without record', tz('gate', 'release', 'require').returncode == 1)
tz('gate', 'release', 'exempt', 'first push')
ok('gate exempt passes', tz('gate', 'release', 'require').returncode == 0)
done()
