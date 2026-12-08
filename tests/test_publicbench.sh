#!/bin/bash
# public benchmark (bench/, docs/BENCHMARK.md): error-line counting, committed raw results agree with each other and
# with the page, --compare works, the page keeps its UNVERIFIED label. Fast: no benchmark run, no network, no model.
Z="$(cd "$(dirname "$0")/.." && pwd)"; pass=0; fail=0; ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
R="$Z/bench/results"
ok "per occurrence: a repeated line hidden once counts as lost; -Wno-error= is not an error" 'python3 -c "
import sys; sys.path.insert(0, \"$Z/bench\"); import run
assert run.err_occ_kept(\"error a\nok\nerror a\nclang -Wno-error=x\n\", \"error a\n\") == (2, 1)
assert run.errors(\"error a\nerror a\n\") == {\"error a\"}"'
ok "summary totals equal the per-input rows (run1, run2)" 'python3 -c "
import json, sys
for d in (\"run1\", \"run2\"):
    rows = json.load(open(\"$R/\" + d + \"/deterministic.json\")); s = json.load(open(\"$R/\" + d + \"/summary.json\"))[\"workloads\"]
    for k, v in s.items():
        rs = [r for r in rows if r[\"workload\"] == k]
        for f in (\"chars_in\", \"chars_out\", \"err_occ\", \"err_occ_kept\", \"err_lines\", \"err_kept\"):
            assert v[f] == sum(r[f] for r in rs), (d, k, f)"'
ok "--compare run1 run2 reproduces" 'python3 "$Z/bench/run.py" --compare "$R/run1" "$R/run2" | grep -q "identical: True"'
ok "page headline numbers come from run1/summary.json" 'python3 -c "
import json; s = json.load(open(\"$R/run1/summary.json\"))[\"workloads\"]; page = open(\"$Z/docs/BENCHMARK.md\", encoding=\"utf-8\").read()
for k in (\"posttool_bash\", \"logc\"):
    v = s[k]; a, b, c, d, e = (v[f] for f in (\"err_occ_kept\", \"err_occ\", \"chars_in\", \"chars_out\", \"saved_pct_all\"))
    for t in (f\"{a:,} / {b:,}\", f\"{c:,} → {d:,}\", f\"{e}%\"):
        assert t in page, (k, t)"'
ok "page marks model savings UNVERIFIED and tokens as ESTIMATE" 'grep -q "UNVERIFIED — PAID TEST REQUIRED" "$Z/docs/BENCHMARK.md" && grep -q "ESTIMATE" "$Z/docs/BENCHMARK.md"'
echo "pass $pass fail $fail"; [ $fail = 0 ]
