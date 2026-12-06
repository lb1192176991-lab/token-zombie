#!/usr/bin/env bash
# deny-rule merge: adds missing rules, keeps user rules, idempotent. Written, not run until owner says.
D="$(cd "$(dirname "$0")/.." && pwd)"; T=$(mktemp -d); P=0; F=0
export CLAUDE_CONFIG_DIR="$T"; echo '{"permissions":{"deny":["Bash(rm -rf /)"]}}' > "$T/settings.json"
python3 "$D/bin/tz-settings.py" --deny >/dev/null
python3 - "$T/settings.json" <<'P' && P=$((P+1)) || { echo "FAIL: merge"; F=$((F+1)); }
import json,sys; d=json.load(open(sys.argv[1]))['permissions']['deny']; assert 'Bash(rm -rf /)' in d and 'Read(**/.env)' in d
P
python3 "$D/bin/tz-settings.py" --deny | grep -q "nothing" && P=$((P+1)) || { echo "FAIL: idempotent"; F=$((F+1)); }
rm -rf "$T"; echo "pass $P fail $F"; [ $F = 0 ]
