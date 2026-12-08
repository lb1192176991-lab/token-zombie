#!/bin/bash
# tz variants + tzmeasure: pick the cheapest passing variant, caps, measure record, fail-open writes. No model call.
Z="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
export TZ_MEASURE_FILE="$T/measure.jsonl"
cat > "$T/res.json" <<'JS'
[{"variant":"a","success":true,"in_tok":100,"out_tok":50,"cost_usd":0.05},
 {"variant":"b","success":true,"in_tok":10,"out_tok":5,"cost_usd":0.01},
 {"variant":"c","success":false,"in_tok":1,"out_tok":1,"cost_usd":0.001}]
JS
python3 "$Z/bin/tzvariants.py" T1 --variants a,b,c --results "$T/res.json" --json > "$T/out.json"
ok "cheapest passing wins (b, not failing c)" "python3 -c \"import json,sys;d=json.load(open('$T/out.json'));sys.exit(0 if d['winner']=='b' and d['passing']==['a','b'] else 1)\""
ok "every variant measured" "[ \$(python3 '$Z/bin/tzmeasure.py' T1 --json | python3 -c 'import json,sys;print(len(json.load(sys.stdin)))') -eq 3 ]"
ok "lesson written" "grep -q '\"winner\": \"b\"' '$T/lessons.jsonl'"
python3 "$Z/bin/tzvariants.py" T2 --variants a,b --results "$T/res.json" --tokens-cap 20 --json > "$T/cap.json"
ok "over-cap variant a never wins (b, 15 tok, is under the 20 cap)" "python3 -c \"import json,sys;d=json.load(open('$T/cap.json'));sys.exit(0 if d['winner']=='b' and 'a' not in d['passing'] else 1)\""
python3 "$Z/bin/tzvariants.py" T3 --variants a --results "$T/res.json" >/dev/null 2>&1; ok "one variant refused (need 2-4)" "[ \$? -eq 2 ]"
python3 "$Z/bin/tzvariants.py" T4 --variants a,b --dry-run --json | grep -q '"runs_nothing": true'; ok "dry run runs nothing" "[ \$? -eq 0 ]"
ok "dry run wrote no measure rows" "[ \$(python3 '$Z/bin/tzmeasure.py' T4 --json | python3 -c 'import json,sys;print(len(json.load(sys.stdin)))') -eq 0 ]"
python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzmeasure
try: tzmeasure.append(task_id='x', bogus=1); sys.exit(1)
except ValueError: sys.exit(0)"; ok "unknown measure field rejected" "[ \$? -eq 0 ]"
TZ_MEASURE_FILE=/proc/nope/x.jsonl python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzmeasure
r=tzmeasure.append(task_id='y'); sys.exit(0 if r['saved'] is False else 1)"; ok "unwritable store fails open" "[ \$? -eq 0 ]"
rm -rf "$T"
echo "test_variants: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
