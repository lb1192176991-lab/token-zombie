#!/bin/bash
# tz level / delegate / hookify / ralph: one small offline test
R="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0; export TZ_HOME=$(mktemp -d); W=$(mktemp -d); cd "$W"
ck(){ if eval "$2"; then P=$((P+1)); else F=$((F+1)); echo "FAIL $1"; fi; }
T="python3 $R/bin/tz"
ck "level default normal" '$T level | grep -q "^level: normal"'
ck "level strict stored" '$T level strict >/dev/null && $T level | grep -q "^level: strict" && $T level text | grep -q "strict"'
ck "delegate text" '$T delegate | grep -q "Haiku"'
ck "hookify new+test+block" '$T hookify new nrm bash "rm\s+-rf" block "no rm" >/dev/null && $T hookify test nrm "rm -rf /x" | grep -q "^match" && $T hookify test nrm "ls" | grep -q "no match" && python3 -c "import sys;sys.path.insert(0,\"$R/bin\");import tzhookify as h;b,m=h.evaluate(\"bash\",{\"command\":\"rm -rf a\"},\"$W\");sys.exit(0 if b and \"no rm\" in m else 1)"'
ck "hookify off" '$T hookify off nrm >/dev/null && $T hookify test nrm "rm -rf /x" | grep -q "no match"'
ck "ralph loop bounded" '$T ralph start "fix tests" --max 2 --promise DONE >/dev/null && python3 -c "
import sys;sys.path.insert(0,\"$R/bin\");import tzralph as r
a=r.decide(\"x\");b=r.decide(\"x\");c=r.decide(\"x\");d=r.decide(\"<promise>DONE</promise>\")
sys.exit(0 if a and b and c is None and d is None else 1)"'
ck "ralph promise ends" '$T ralph start "t" --max 5 --promise OK >/dev/null && python3 -c "import sys;sys.path.insert(0,\"$R/bin\");import tzralph as r;sys.exit(0 if r.decide(\"<promise>OK</promise>\") is None else 1)" && $T ralph status | grep -q "ended"'
echo "levels: pass $P, fail $F"; [ $F = 0 ]
