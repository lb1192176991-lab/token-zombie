#!/usr/bin/env bash
# tz do router: help, unknown verb, lossy gate, status. Written, not run until owner says.
D="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0; export TZ_STATE=$(mktemp -d)
ok(){ if eval "$2"; then P=$((P+1)); else echo "FAIL: $1"; F=$((F+1)); fi; }
ok help 'python3 "$D/bin/tz" do | grep -q "ONE\|one entry"'
ok unknown '! python3 "$D/bin/tz" do bogus 2>/dev/null'
ok lossy-gate '! python3 "$D/bin/tz" do shrink --lossy x 2>&1 | grep -v "is off" | grep -q .'
ok status 'python3 "$D/bin/tz" do status | grep -q caveman'
ok finish-refuses 'out=$(python3 "$D/bin/tz" do finish --no-test "none" 2>&1); [ $? != 0 ] && echo "$out" | grep -q "NOT READY"'
ok finish-needs-arg '! python3 "$D/bin/tz" do finish 2>/dev/null'
ok oss-100x-off 'python3 "$D/bin/tz" do status | grep "^100x" | grep -q " off "'
ok judge-dry 'python3 "$D/bin/tz" do judge 2>&1 | grep -q "nothing to judge\|Re-run with --yes"'
ok mutate-usage '! python3 "$D/bin/tz" do mutate 2>/dev/null'
ok mutate-restores 'printf "def f(a):\n    return a == 1\n" > "$TZ_STATE/m.py"; printf "import sys;sys.path.insert(0,\"$TZ_STATE\")\nfrom m import f\nassert f(1)\n" > "$TZ_STATE/t.py"; python3 "$D/bin/tz" do mutate "$TZ_STATE/m.py" --test "python3 $TZ_STATE/t.py" | grep -q "1/1"; grep -q "a == 1" "$TZ_STATE/m.py"'
ok sizes-usage '! python3 "$D/bin/tz" do sizes 2>/dev/null'
echo "pass $P fail $F"; [ $F = 0 ]
