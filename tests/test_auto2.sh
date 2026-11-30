#!/bin/bash
# url_queue + product_router (bin/tzauto.py) through the real guard hook; latency of the hook on a big prompt
Z="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0
ok(){ if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
T=$(mktemp -d); mkdir -p "$T/handoffs"
printf '| Product | Folder | What | Read first |\n|---|---|---|---|\n| EditSutra | ~/EditSutra | x | HANDOFF.md |\n| Zed Tool | ~/zedtool | y | README.md |\n' > "$T/handoffs/PRODUCT-MAP.md"
U=""; for i in 1 2 3 4 5 6; do U="$U https://example.com/editsutra-$i"; done; U="$U https://github.com/a/b https://example.com/zzz"
J=$(python3 -c "import json,sys;print(json.dumps({'hook_event_name':'UserPromptSubmit','session_id':'t$$','cwd':'$T','prompt':sys.argv[1]}))" "$U")
D=$(mktemp -d); Q=$(echo "$J" | CLAUDE_PLUGIN_ROOT="$Z" HOME="$D" sh "$Z/bin/tzpy" "$Z/bin/tz-guard.py")
ok "url_queue is off by default" '[[ "$Q" != *"url_queue:"* && -z "$(ls "$T"/handoffs/urlq-* 2>/dev/null)" ]]'
rm -rf "$D"
ok "decision_capture is off by default" 'python3 -c "import sys,os;sys.path.insert(0,\"$(cd "$(dirname "$0")/.." && pwd)/bin\");os.environ[\"HOME\"]=\"/nonexistent\";import tzlib;assert not tzlib.FEATURES[\"decision_capture\"]"'
export TZ_FEAT_URL_QUEUE=1 TZ_FEAT_DECISION_CAPTURE=1
O=$(echo "$J" | CLAUDE_PLUGIN_ROOT="$Z" HOME="$T" sh "$Z/bin/tzpy" "$Z/bin/tz-guard.py")
ok "url_queue message in hook output" '[[ "$O" == *"url_queue: 8 URLs"* ]]'
ok "queue file has 8 rows, none dropped" '[ "$(grep -c "^| [0-9]" "$T"/handoffs/urlq-*.md)" = 8 ]'
ok "editsutra URLs sorted to EditSutra" '[ "$(grep -c "| EditSutra |" "$T"/handoffs/urlq-*.md)" = 6 ]'
ok "github repo gets licence check hint" 'grep -q "gh api repos/a/b/license" "$T"/handoffs/urlq-*.md'
ok "4 URLs: no queue" '! echo "{\"hook_event_name\":\"UserPromptSubmit\",\"session_id\":\"u$$\",\"cwd\":\"$T\",\"prompt\":\"https://a.com/1 https://a.com/2 https://a.com/3 https://a.com/4\"}" | CLAUDE_PLUGIN_ROOT="$Z" HOME="$T" sh "$Z/bin/tzpy" "$Z/bin/tz-guard.py" | grep -q url_queue'
mkdir -p "$T/EditSutra"; ok "product router names read-first" '[[ "$(cd "$Z/bin" && HOME="$T" python3 -c "import tzauto;print(tzauto.product_router({\"cwd\":\"$T/EditSutra\"}))")" == *"HANDOFF.md"* ]]'
ok "router: unknown cwd -> empty" '[ -z "$(cd "$Z/bin" && python3 -c "import tzauto;print(tzauto.product_router({\"cwd\":\"/nonexistent\"}))")" ]'
# choice flow: unsure product / licence -> AskUserQuestion instruction once; remembered answer silences it
ok "unsorted host asks via AskUserQuestion" '[[ "$O" == *"AskUserQuestion"* && "$O" == *"product:example.com"* ]]' 
ok "github repo asks licence bucket" '[[ "$O" == *"licence:a/b"* ]]'
TZ_HOME="$T/h" python3 "$Z/bin/tzchoice.py" set product:example.com EditSutra >/dev/null; TZ_HOME="$T/h" python3 "$Z/bin/tzchoice.py" set licence:a/b Skip >/dev/null
O2=$(echo "$J" | CLAUDE_PLUGIN_ROOT="$Z" HOME="$T" TZ_HOME="$T/h" sh "$Z/bin/tzpy" "$Z/bin/tz-guard.py")
ok "answered choices are not asked twice" '[[ "$O2" != *"AskUserQuestion"* ]]'
ok "tz choice get returns the saved answer" '[ "$(TZ_HOME="$T/h" python3 "$Z/bin/tzchoice.py" get licence:a/b)" = Skip ]'
# decision capture at Stop
TP="$T/t.jsonl"; echo '{"type":"user","message":{"role":"user","content":"Yes, step 3 and no paid tests"}}' > "$TP"
S=$(python3 -c "import json;print(json.dumps({'hook_event_name':'Stop','session_id':'s$$','cwd':'$T','transcript_path':'$TP','last_assistant_message':'ok'}))")
echo "$S" | CLAUDE_PLUGIN_ROOT="$Z" HOME="$T" TZ_HOME="$T/h" sh "$Z/bin/tzpy" "$Z/bin/tz-guard.py" >/dev/null
ok "Stop writes the owner decision line" 'grep -q "owner: Yes, step 3 and no paid tests" "$T"/handoffs/$(date +%Y-%m-%d).md'
echo '{"type":"user","message":{"role":"user","content":"what is the time"}}' > "$TP"; B=$(wc -l < "$T"/handoffs/$(date +%Y-%m-%d).md)
python3 -c "import sys;sys.path.insert(0,'$Z/bin');import tzauto;tzauto.capture_decisions({'cwd':'$T','transcript_path':'$TP'})"
ok "non-decision message writes nothing" '[ "$(wc -l < "$T"/handoffs/$(date +%Y-%m-%d).md)" = "$B" ]'
# tz doc: offline lookup
D=$(mktemp -d); mkdir -p "$D/docs"; printf '# Widget\n\n## Install\nRun frobnicate to install the widget.\n' > "$D/docs/a.md"
ok "tz doc finds a section offline" '[[ "$(cd "$D" && HOME="$T" TZ_HOME="$T/h" python3 "$Z/bin/tz" doc frobnicate 2>&1)" == *"a.md"* ]]'
ok "tz doc with no docs says so" '[[ "$(cd "$(mktemp -d)" && HOME="$T" python3 "$Z/bin/tz" doc x 2>&1)" == *"no Markdown"* ]]'
echo "auto2: pass $P fail $F"; [ $F = 0 ]
