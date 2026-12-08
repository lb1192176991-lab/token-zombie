#!/bin/bash
# tz verify: passing evidence is ok; missing or failing evidence is refused.
R=$(cd "$(dirname "$0")/.." && pwd); P=0; F=0
ok() { if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
V="python3 $R/bin/tzverify.py --json"
ok "passing test is ok" "$V 'done' '{\"test\":{\"cmd\":\"t\",\"exit\":0}}' | grep -q '\"ok\": true'"
ok "failing test is refused" "$V 'done' '{\"test\":{\"cmd\":\"t\",\"exit\":1}}' | grep -q '\"ok\": false'"
ok "no evidence is refused" "$V 'done' '{}' | grep -q 'no test evidence'"
ok "no_test_reason is accepted" "$V 'done' '{\"no_test_reason\":\"no runner\"}' | grep -q '\"ok\": true'"
ok "empty claim is refused" "$V '' '{\"no_test_reason\":\"x\"}' | grep -q 'claim is empty'"
ok "missing file is refused" "$V 'done' '{\"no_test_reason\":\"x\",\"files\":[\"/no/such/file\"]}' | grep -q 'file missing'"
ok "stale proof is refused" "$V 'done' '{\"no_test_reason\":\"x\",\"stale\":2}' | grep -q 'stale'"
echo "verify: pass $P fail $F"; [ $F = 0 ]
