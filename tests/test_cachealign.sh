#!/bin/bash
# tz cachealign: finds dates, timestamps, UUIDs, epochs; stable text and read-only. No model call.
Z="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
printf 'Stable rule one\nToday is 2026-12-08\nRun 1f3eb06e-72d8-4c1a-9a0b-aaaaaaaaaaaa started\nSee handoffs/2026-12-08.md\nLog at 2026-12-08 13:39:00\n' > "$T/f.md"
printf 'Only stable text\n' > "$T/clean.md"
python3 "$Z/bin/tzcachealign.py" "$T/f.md" --json > "$T/o.json"
ok "finds 3 volatile lines (date, uuid, timestamp)" "python3 -c \"import json,sys;h=json.load(open('$T/o.json'))['$T/f.md'];sys.exit(0 if [x['line'] for x in h]==[2,3,5] and [x['kind'] for x in h]==['date','uuid','timestamp'] else 1)\""
ok "clean file has no hits" "python3 '$Z/bin/tzcachealign.py' '$T/clean.md' --json | grep -q '\[\]'"
ok "file is not modified" "[ \"\$(cat '$T/f.md' | wc -l)\" -eq 5 ]"
rm -rf "$T"; echo "test_cachealign: $pass passed, $fail failed"; [ "$fail" -eq 0 ]
