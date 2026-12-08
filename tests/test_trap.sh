#!/bin/bash
# tz trap: plant, hook block, log scan, safe removal.
R=$(cd "$(dirname "$0")/.." && pwd); P=0; F=0
ok() { if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
T=$(mktemp -d); export HOME="$T/home"; mkdir -p "$HOME" "$T/proj/sub"; D="$T/proj"
echo keep > "$D/admin-credentials.backup.txt"
python3 "$R/bin/tztrap.py" plant "$D" >/dev/null
M=$(python3 -c "import json;print(json.load(open('$D/.tz/traps.json'))['traps'][0]['marker'])")
hook() { printf '{"hook_event_name":"PreToolUse","session_id":"s1","cwd":"%s","tool_name":"%s","tool_input":%s}' "$D/sub" "$1" "$2" | python3 "$R/bin/tz-guard.py"; }
ok "never overwrites an existing file" '[ "$(cat "$D/admin-credentials.backup.txt")" = keep ]'
ok "hook blocks reading a decoy" 'hook Read "{\"file_path\":\"$D/config/prod-master-key.old\"}" | grep -q "TOKEN ZOMBIE trap"'
ok "hook blocks a command carrying a marker" 'hook Bash "{\"command\":\"echo $M\"}" | grep -q "\"deny\""'
ok "ordinary call is not blocked" '! hook Bash "{\"command\":\"ls\"}" | grep -q "TOKEN ZOMBIE trap"'
ok "hits are recorded" '[ "$(wc -l < "$D/.tz/trap-hits.jsonl" | tr -d " ")" = 2 ]'
ok "scan finds a base64 copy" 'printf "%s" "$M" | base64 > "$T/enc.log"; python3 "$R/bin/tztrap.py" scan "$T/enc.log" --dir "$D"; [ $? = 1 ]'
echo "GET /x token=$M" > "$T/access.log"; echo "GET / ok" > "$T/clean.log"
ok "scan finds a marker in a log" 'python3 "$R/bin/tztrap.py" scan "$T/access.log" --dir "$D"; [ $? = 1 ]'
ok "scan passes a clean log" 'python3 "$R/bin/tztrap.py" scan "$T/clean.log" --dir "$D"'
echo changed > "$D/.tz-internal-api.txt"
ok "list shows a changed decoy" 'python3 "$R/bin/tztrap.py" list "$D" | grep -q "internal-api.txt (changed)"'
python3 "$R/bin/tztrap.py" rm "$D" >/dev/null
ok "rm deletes only unchanged decoys" '[ ! -e "$D/config/prod-master-key.old" ] && [ -e "$D/.tz-internal-api.txt" ] && [ -e "$D/admin-credentials.backup.txt" ]'
D2="$T/proj2"; mkdir -p "$D2"; echo keep > "$D2/admin-credentials.backup.txt"
# Windows chmod only sets or clears the read-only flag: there compare read-only (ro) vs writable (rw); elsewhere the exact mode.
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WIN=1;; *) WIN=;; esac
MODE() { python3 -c "import os,sys,stat;m=os.stat(sys.argv[1]).st_mode;print(('rw' if m & stat.S_IWRITE else 'ro') if sys.argv[2] else oct(m)[-3:])" "$1" "$WIN"; }
W() { [ -n "$WIN" ] && echo "$2" || echo "$1"; }
python3 "$R/bin/tztrap.py" apply "$D2" >/dev/null
ok "apply plants and hardens decoys read-only" '[ "$(MODE "$D2/config/prod-master-key.old")" = "$(W 400 ro)" ]'
ok "apply never touches a real file" '[ "$(MODE "$D2/admin-credentials.backup.txt")" = "$(W 644 rw)" ]'
python3 "$R/bin/tztrap.py" restore "$D2" >/dev/null
ok "restore puts the original mode back" '[ "$(MODE "$D2/config/prod-master-key.old")" = "$(W 644 rw)" ]'
ok "restore deletes harden.json" '[ ! -e "$D2/.tz/harden.json" ]'
rm -rf "$T"; echo "trap: pass $P fail $F"; [ $F = 0 ]
