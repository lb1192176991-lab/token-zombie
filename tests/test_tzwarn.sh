#!/bin/bash
# tzwarn: cache-cold/warn line, cold-send $ estimate, idle line, once-per-event, off switches. Fake TZ_STATE, no network.
Z="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
w() { TZ_STATE="$T/s$1" python3 "$Z/bin/tzwarn.py"; }
COLD='{"session_id":"a","model":"claude-opus-5-5","prompt_cache":{"warm":false,"recache_tokens_if_cold":200000}}'
o=$(echo "$COLD" | w 1); ok "cold line + money" '[[ $o == *"cache is cold"* && $o == *"switching model"* && $o == *"\$2.00 EST"* ]]'
o=$(echo "$COLD" | TZ_STATE="$T/s1" python3 "$Z/bin/tzwarn.py"); ok "once per event" '[ -z "$o" ]'
o=$(echo "$COLD" | TZ_FEAT_CACHE=0 w 2); ok "TZ_FEAT_CACHE=0 silent" '[ -z "$o" ]'
o=$(echo '{"session_id":"a","prompt_cache":{"warm":false,"recache_tokens_if_cold":1000}}' | w 3); ok "small chat silent" '[ -z "$o" ]'
EXP=$(python3 -c "import time;print(int(time.time())+120)")
o=$(echo "{\"session_id\":\"b\",\"prompt_cache\":{\"warm\":true,\"expires_at\":$EXP,\"recache_tokens_if_cold\":90000}}" | w 4); ok "warn: cold in N min" '[[ $o == *"cache cold in "* ]]'
o=$(echo '{"session_id":"c","prompt_cache":{"warm":true,"ttl":3000,"recache_tokens_if_cold":90000}}' | w 5); ok "warm long: silent" '[ -z "$o" ]'
L='{"session_id":"d","loops":["x"]}'
o=$(echo "$L" | w 6); ok "idle line" '[[ $o == *"idle check-in"* ]]'
o=$(echo "$L" | TZ_STATE="$T/s6" python3 "$Z/bin/tzwarn.py"); ok "idle once per session" '[ -z "$o" ]'
o=$(echo "$L" | TZ_FEAT_IDLEWARN=0 w 7); ok "TZ_FEAT_IDLEWARN=0 silent" '[ -z "$o" ]'
o=$(echo '{"session_id":"e"}' | w 8); ok "nothing active: silent" '[ -z "$o" ]'
o=$(echo 'not json' | w 9); ok "bad input: silent, no crash" '[ -z "$o" ]'
echo "tzwarn: pass $pass fail $fail"; [ $fail = 0 ]
