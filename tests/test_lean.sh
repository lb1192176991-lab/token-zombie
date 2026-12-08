#!/bin/bash
# lean-code pack: Stop diff checks, DEBT.md, per-task report, false-done auto-test + choice, subagent hint, rtk filters (no LLM, no network)
Z="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0
ok(){ if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
T=$(mktemp -d); export TZ_HOME="$T/h"; mkdir -p "$T/p/src" "$T/p/lib"; cd "$T/p"; git init -q; git config user.email a@b; git config user.name a
printf 'def existing_helper():\n    return 1\n' > lib/h.py; printf 'x=1\n' > src/m.py; git add -A; git commit -qm init
cat > src/m.py <<'P'
import os, json
def existing_helper():
    return 2
def lonely_func():
    # shortcut: linear scan, switch to index at 10k rows
    return json.dumps(1)
P
printf 'requests\n' > requirements.txt
L(){ python3 -c "import sys,json;sys.path.insert(0,'$Z/bin');import tzlean;print(json.dumps(tzlean.stop({'cwd':'$T/p','session_id':'s1'},$1,$2)))"; }
O=$(L "''" 0)
ok "unused import found" '[[ "$O" == *"unused import: os in src/m.py"* ]]'
ok "same-name definition flagged (reuse)" '[[ "$O" == *"existing_helper"* ]]'
ok "never-referenced def flagged" '[[ "$O" == *"never referenced after definition: lonely_func"* ]]'
ok "unused dependency flagged" '[[ "$O" == *"dependency requests added"* ]]'
ok "shortcut comment logged to DEBT.md" 'grep -q "shortcut: linear scan" handoffs/DEBT.md'
ok "same findings not repeated for the session" '[[ "$(L "\"\"" 0)" != *"diff check"* ]]'
PR(){ python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.prompt({'session_id':'$1','cwd':'$T/p','prompt':'hi'}))"; }
P1=$(PR s1); P2=$(PR s1)
ok "next prompt shows pending lines once" '[[ "$P1" == *"diff check"* && -z "$P2" ]]'
printf 'KEY = "AKIA%s"\n' ABCDEFGHIJKLMNOP > src/cfg.py
O=$(python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.findings('$T/p')[0])"); ok "secret in added lines flagged" '[[ "$O" == *"possible secret in added lines: src/cfg.py"* ]]'; rm src/cfg.py
# oversized + spread
for i in $(seq 1 450); do echo "v$i = $i"; done > src/big.py; mkdir -p a b c; echo 1 > a/x.json; echo 1 > b/x.json; echo 1 > c/x.json
O=$(python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.findings('$T/p')[0])")
ok "oversized diff flagged" '[[ "$O" == *"diff adds"* ]]'; ok "files spread flagged" '[[ "$O" == *"areas"* ]]'
# per-task token report
python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;tzlean.prompt({'session_id':'s2','cwd':'$T/p','prompt':'build the thing'},10000)"
L2=$(python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.stop({'cwd':'$T/p','session_id':'s2'},'',45000))")
ok "task report says ~35k" '[[ "$L2" == *"~35k tokens"* ]]'; ok "tz tasks lists it" '[[ "$(python3 $Z/bin/tz tasks)" == *"build the thing"* ]]'
# false-done auto-test: detect, ask once, never when "never", run when "always"
mkdir -p "$T/q/tests"; cd "$T/q"; git init -q; printf 'test:\n\ttrue\n' > Makefile
ok "test command detected (make test)" '[[ "$(python3 -c "import sys;sys.path.insert(0,\"$Z/bin\");import tzlean;print(tzlean.detect_test_cmd(\"$T/q\"))")" == *"make test"* ]]'
S(){ python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.stop({'cwd':'$T/q','session_id':'$1'},'claim',0))"; }
S s3 >/dev/null; A=$(python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.prompt({'session_id':'s3','cwd':'$T/q','prompt':'x'}))")
ok "no answer yet -> AskUserQuestion asked once" '[[ "$A" == *"AskUserQuestion"* && "$A" == *"autotest"* ]]'
python3 "$Z/bin/tzchoice.py" set "autotest:$T/q" never >/dev/null; ok "never -> no test started, no ask" '[[ "$(S s4)" != *"running"* ]] && [ ! -f "$TZ_HOME/askauto-s4" ]'
python3 "$Z/bin/tzchoice.py" set "autotest:$T/q" always >/dev/null; ok "always -> test started" '[[ "$(S s5)" == *"running"* ]]'
for _ in $(seq 1 120); do [ -s "$TZ_HOME/autotest-s5" ] && break; sleep 0.5; done; R=$(python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.prompt({'session_id':'s5','cwd':'$T/q','prompt':'x'}))")
ok "result on next prompt (PASSED)" '[[ "$R" == *"auto-test"*PASSED* ]]'
rm -rf "$T/q3"; cp -R "$T/q" "$T/q3"
PY="import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.stop({'cwd':'$T/q3','session_id':'s6'},'claim',0))"
ok "approval is per folder: another folder is not run" '[[ "$(python3 -c "$PY")" != *"running"* ]] && [ -f "$TZ_HOME/askauto-s6" ]'
# subagent hint once
H1=$(python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.prompt({'session_id':'s6','cwd':'$T/q','prompt':'search all the files for foo'}))")
H2=$(python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzlean;print(tzlean.prompt({'session_id':'s6','cwd':'$T/q','prompt':'audit every module'}))")
ok "bulk prompt -> subagent hint once" '[[ "$H1" == *"cheap subagent"* && -z "$H2" ]]'
# rtk filters: shrink, keep the error
f(){ python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzrtk;t=sys.stdin.read();n,nm=tzrtk.apply(t,'$1');print(nm, len(n or '')<len(t)*0.9, '$2' in (n or ''))"; }
ok "docker filter keeps error" '[ "$( (for i in $(seq 40); do echo "#$i DONE 0.1s"; done; echo "ERROR: failed to solve") | f "docker build ." "ERROR: failed")" = "docker True True" ]'
ok "pip filter keeps error" '[ "$( (for i in $(seq 40); do echo "Collecting p$i"; done; echo "ERROR: no matching") | f "pip install x" "ERROR: no")" = "pip True True" ]'
ok "make filter keeps compiler error" '[ "$( (for i in $(seq 30); do echo "make[1]: Entering directory /x"; done; echo "a.c:1: error: bad") | f "make all" "a.c:1: error")" = "make True True" ]'
ok "curl filter keeps body" '[ "$( (echo "  % Total    % Received"; for i in $(seq 20); do echo "  0   100    0     0    0     0      0      0 --:--:--"; done; echo "{\"ok\":1}") | f "curl http://x" "ok")" = "curl True True" ]'
ok "ls/find/grep/kubectl capped" '[ "$( (seq 300) | f "grep -rn foo ." "[TZ:")" = "grep True True" ] && [ "$( (seq 300) | f "kubectl logs p" "[TZ:")" = "kubectl True True" ]'
echo "lean: pass $P fail $F"; [ $F = 0 ]
