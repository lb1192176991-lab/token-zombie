#!/bin/bash
# tzsession: threshold fires once, handoff valid, standing-permission flag read, "never" never starts a session, split groups are disjoint (no model, no network)
Z="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0
ok(){ if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
T=$(mktemp -d); export TZ_HOME="$T/h" HOME="$T"; mkdir -p "$T/p/src"; cd "$T/p"; git init -q; git config user.email a@b; git config user.name a
echo 'def a(): pass' > src/a.py; echo 'def b(): pass' > src/b.py; git add -A; git commit -qm "first"; echo 'x' >> src/a.py
py(){ python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzsession as s;$1"; }
SL(){ py "print(s.size_line({'session_id':'$1','cwd':'$T/p','prompt':'next thing'},$2))"; }
ok "below 60k: nothing" '[ -z "$(SL a1 30)" ]'
O=$(SL a2 65); ok "60k tier fires once" '[[ "$O" == *"65k tokens"* && "$O" == *"Handoff written first"* && -z "$(SL a2 66)" ]]'
H=$(ls "$T"/p/handoffs/2026-*.md | head -1); ok "handoff file valid (5 sections, <=30 lines)" 'py "import sys;sys.exit(0 if s.valid(\"$H\") else 1)"'
ok "handoff lists the commit and the changed file" 'grep -q "first" "$H" && grep -q "src/a.py" "$H"'
O=$(SL a2 105); ok "100k tier fires separately and asks the standing question" '[[ "$O" == *"hand off now"* && "$O" == *"AskUserQuestion"* && "$O" == *"autosession"* ]]'
python3 "$Z/bin/tzchoice.py" set autosession "yes always" >/dev/null
ok "flag read: always -> start_session instruction, no card" '[[ "$(SL a3 105)" == *"start_session"*"user_asked"* && "$(SL a4 105)" != *"AskUserQuestion"* ]]'
python3 "$Z/bin/tzchoice.py" set autosession never >/dev/null
O=$(SL a5 105); ok "never -> no start_session, only the new-chat line" '[[ "$O" != *start_session* && "$O" == *"new chat, say: read"* ]]'
ok "never + split -> do not start sessions" '[[ "$(py "print(s.split_text([\"edit src/a.py\",\"edit src/b.py\"],\"$T/p\"))")" == *"do not start sessions"* ]]'
python3 "$Z/bin/tzchoice.py" set autosession "yes always" >/dev/null
D=$(py "import json;d=s.disjoint(['fix src/a.py bug','refactor src/a.py names','tune src/b.py'],'$T/p');print(json.dumps([sorted(g['files']) for g in d['groups']]),d['parallel'],d['serial_merged'])")
ok "overlapping tasks share a group; disjoint stays parallel" '[[ "$D" == *"[[\"src/a.py\"], [\"src/b.py\"]] 2 1"* ]]'
ok "no two groups share a file" 'py "import itertools;d=s.disjoint([\"x src/a.py\",\"y src/b.py\",\"z lib/c.py\"],\"$T/p\");g=[set(x[\"files\"]) for x in d[\"groups\"]];sys_=all(not(a&b) for a,b in itertools.combinations(g,2));import sys;sys.exit(0 if sys_ else 1)"'
ok "max 4 parallel" '[ "$(py "print(s.disjoint([\"t%d src/f%d.py\" % (i,i) for i in range(7)],\"$T/p\")[\"parallel\"])")" = 4 ]'
ok "always + split -> start now, one line per child session" '[[ "$(py "print(s.split_text([\"edit src/a.py\",\"edit src/b.py\"],\"$T/p\"))")" == *"start them now"*"one line per child session"* ]]'
ok "merge list asks before merging" '[[ "$(cd $T/p && git worktree add -q ../w1 -b child1 >/dev/null 2>&1; py "print(s.merge_list(\"$T/p\"))")" == *"child1"*"AskUserQuestion"* ]]'
echo "session: pass $P fail $F"; [ $F = 0 ]
