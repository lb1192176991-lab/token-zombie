#!/bin/bash
# Free tests for tzradar, tzautolog, tzcache --nudge, tzdiffcheck, tzmoney (fake gh, temp git repo, fake transcripts). No network, no model.
Z="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0
ok(){ if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
T=$(mktemp -d); export TZ_STATE="$T/state" HOME="$T/home"; mkdir -p "$HOME"
# ---- fake gh: reads $T/gh.json {path: json|string}; missing path -> exit 1
cat > "$T/gh" <<'PY'
#!/usr/bin/env python3
import json, sys, os
p = [a for a in sys.argv[2:] if not a.startswith('-') and a != 'Accept: application/vnd.github.raw'][0]
d = json.load(open(os.environ['FAKE_GH']))
if p not in d: sys.exit(1)
v = d[p]; print(v if isinstance(v, str) else json.dumps(v))
PY
chmod +x "$T/gh"; export TZ_GH="$T/gh" FAKE_GH="$T/gh.json"
mk(){ python3 - "$1" "$2" "$3" "$4" <<'PY'
import json, sys
rel, sha, lic, cl = sys.argv[1:]
d = {}
for r in ['affaan-m/everything-claude-code','JuliusBrussee/caveman','DietrichGebert/ponytail','thedotmack/claude-mem','jarrodwatts/claude-hud','OthmanAdi/planning-with-files','rtk-ai/rtk','microsoft/LLMLingua','yamadashy/repomix','microsoft/markitdown','aovestdipaperino/tokensave','zzet/gortex','safishamsi/graphify','anthropics/single-agent-loop-kit','google-research/harness2','cloudflare/security-audit-skill','ggml-org/llama.cpp']:
    d['repos/'+r] = {'pushed_at':'2026-12-0%sT00:00:00Z' % sha[-1], 'license': {'spdx_id': lic}}
    d['repos/%s/releases/latest' % r] = {'tag_name': rel}
    d['repos/%s/commits?per_page=1' % r] = [{'sha': sha*7, 'commit': {'message': 'msg %s' % sha}}]
del d['repos/zzet/gortex']  # simulates a wrong name
d['repos/anthropics/claude-code/contents/CHANGELOG.md'] = cl
json.dump(d, open(sys.argv[0] if False else __import__('os').environ['FAKE_GH'], 'w'))
PY
}
CL1=$'# Changelog\n## 2.1.0\n- fix typo\n## 2.0.9\n- old'
CL2=$'# Changelog\n## 2.2.0\n- Added hooks timeout option\n- unrelated\n## 2.1.0\n- fix typo\n## 2.0.9\n- old'
# ---- radar
mk v1 1 MIT "$CL1"
O=$(python3 "$Z/bin/tzradar.py" run)
ok "radar seeds 17 watch entries" '[ "$(python3 -c "import json,os;print(len(json.load(open(os.environ[\"TZ_STATE\"]+\"/radar-watch.json\"))))")" = 17 ]'
ok "radar first run is baseline, no release noise" '[[ "$O" != *"new release"* && "$O" == *"claude-code changelog: baseline at 2.1.0"* ]]'
ok "radar reports unreadable repo" '[[ "$O" == *"zzet/gortex: not found"* ]]'
ok "radar second run unchanged" '[[ "$(python3 "$Z/bin/tzradar.py" run)" != *"new release"* ]]'
ok "due: not due right after run" '! python3 "$Z/bin/tzradar.py" due'
mk v2 2 MIT "$CL2"
O=$(python3 "$Z/bin/tzradar.py" run)
ok "radar reports new release v2" '[[ "$O" == *"caveman: new release v2 (was v1)"* ]]'
ok "radar reports new commit" '[[ "$O" == *"new commits, latest 2222222"* ]]'
ok "radar changelog lists keyword item only" '[[ "$O" == *"claude-code 2.2.0: Added hooks timeout option"* && "$O" != *"unrelated"* ]]'
ok "no licence flag while permissive" '[[ "$O" != *"LICENCE CHANGED"* ]]'
mk v3 3 GPL-3.0 "$CL2"
O=$(python3 "$Z/bin/tzradar.py" run)
ok "licence change to GPL flags STOP COPYING" '[[ "$O" == *"LICENCE CHANGED MIT -> GPL-3.0"* && "$O" == *"STOP COPYING"* ]]'
python3 -c "import json,os;p=os.environ['TZ_STATE']+'/radar-state.json';d=json.load(open(p));d['last_run']=1;json.dump(d,open(p,'w'))"
ok "due: old run is due" 'python3 "$Z/bin/tzradar.py" due'
ok "radar never writes outside state dir" '[ -z "$(find "$HOME" -newer "$T/gh" -type f ! -path "$TZ_STATE/*")" ]'
# ---- tzautolog
A="python3 $Z/bin/tzautolog.py"
ok "default ON for read-only automation" '$A status | grep -q "^cache-nudge *ON"'
ok "default OFF for file-changing automation" '$A status | grep -q "^auto-commit *off"'
ok "once fires first time" '[ "$($A once cache-nudge k1 hello)" = hello ]'
ok "once dedupes same key" '[ -z "$($A once cache-nudge k1 hello)" ]'
ok "once fires for new key" '[ "$($A once cache-nudge k2 hello)" = hello ]'
$A off cache-nudge >/dev/null
ok "off switch silences it" '[ -z "$($A once cache-nudge k3 hello)" ]'
$A on cache-nudge >/dev/null
ok "on switch restores it" '[ "$($A once cache-nudge k3 hello)" = hello ]'
ok "ttl allows refire" '[ "$($A once size-warn t1 x --ttl 0)" = x ] && [ "$($A once size-warn t1 x --ttl 0)" = x ]'
ok "unknown automation is off (safe)" '[ -z "$($A once nonsense k x)" ]'
ok "log has fired entries" 'grep -q "cache-nudge.fired.k1" "$TZ_STATE/auto.log"'
ok "suggest fills text" '[[ "$($A suggest chat_large k=300)" == *"~300k"*"handoff"* ]]'
# ---- tzcache nudge
mkt(){ python3 - "$1" "$2" "$3" <<'PY'
import json, sys, datetime as D
mins, ctx, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
t = (D.datetime.now(D.timezone.utc) - D.timedelta(minutes=mins)).isoformat().replace('+00:00', 'Z')
open(out, 'w').write(json.dumps({'timestamp': t, 'message': {'id': 'm1', 'model': 'claude-sonnet-5-5', 'usage': {'input_tokens': 10, 'cache_read_input_tokens': ctx, 'cache_creation_input_tokens': 0, 'output_tokens': 1000}}}) + '\n')
PY
}
C="python3 $Z/bin/tzcache.py"
mkt 5 100000 "$T/warm.jsonl"; mkt 57 100000 "$T/warn.jsonl"; mkt 90 100000 "$T/cold.jsonl"; mkt 90 1000 "$T/smallcold.jsonl"
ok "tzcache default output unchanged (WARM)" '$C "$T/warm.jsonl" | grep -q "^cache WARM: 5[0-9] min left$"'
ok "tzcache default output unchanged (COLD)" '$C "$T/cold.jsonl" | grep -q "^cache COLD: next message re-sends ~100k tokens"'
ok "nudge silent when warm" '[ -z "$($C "$T/warm.jsonl" --nudge)" ]'
ok "nudge fires under 5 min left" '[[ "$($C "$T/warn.jsonl" --nudge)" == *"cache goes cold"* ]]'
ok "nudge deduped on second call" '[ -z "$($C "$T/warn.jsonl" --nudge)" ]'
ok "nudge on cold big chat" '[[ "$($C "$T/cold.jsonl" --nudge)" == *"cache is cold"*"100k"* ]]'
ok "nudge silent on cold small chat" '[ -z "$($C "$T/smallcold.jsonl" --nudge)" ]'
$A off cache-nudge >/dev/null; mkt 91 100000 "$T/cold2.jsonl"
ok "nudge respects off switch" '[ -z "$($C "$T/cold2.jsonl" --nudge)" ]'
$A on cache-nudge >/dev/null; mkt 92 100000 "$T/cold3.jsonl"
ok "--hook prints additionalContext JSON" '$C "$T/cold3.jsonl" --hook | python3 -c "import json,sys;d=json.load(sys.stdin);assert d[\"hookSpecificOutput\"][\"additionalContext\"]"'
# ---- tzdiffcheck
R="$T/repo"; git init -q "$R"; git -C "$R" config user.email t@t; git -C "$R" config user.name t; git -C "$R" config core.autocrlf false
python3 -c "print('\n'.join('line %d' % i for i in range(60)))" > "$R/a.txt"; seq 1 10 > "$R/b.txt"; git -C "$R" add -A; git -C "$R" commit -qm init
D="python3 $Z/bin/tzdiffcheck.py --repo $R"
ok "diffcheck clean tree" '$D | grep -q "diff ok"'
sed -i.bak 's/$/\r/' "$R/a.txt"; rm "$R/a.txt.bak"
ok "diffcheck flags CRLF rewrite" '! $D && $D | grep -q "LINE-ENDINGS: a.txt"'
git -C "$R" checkout -q a.txt; seq 1 500 > "$R/b.txt"
ok "diffcheck flags huge single file" '! $D && $D | grep -q "HUGE-FILE-DIFF: b.txt"'
ok "diffcheck limits are tunable" '$D --max-file 9999 --max-total 9999 | grep -q "diff ok"'
# ---- tzmoney
python3 - "$T/u.jsonl" <<'PY'
import json, sys
u = {'input_tokens': 1000, 'cache_read_input_tokens': 1000000, 'cache_creation_input_tokens': 100000, 'output_tokens': 10000}
m = {'id': 'x1', 'model': 'claude-sonnet-5-5', 'usage': u}
open(sys.argv[1], 'w').write('\n'.join(json.dumps({'timestamp': '2026-12-06T00:00:00Z', 'message': m}) for _ in range(2)) + '\n')  # same id twice: counted once
PY
M=$(python3 "$Z/bin/tzmoney.py" "$T/u.jsonl" --json)
# sonnet 3/15: uncached 0.003 + read 1M*0.3=0.30 + write 0.1M*3.75=0.375 + out 0.15 = 0.828; without cache 1.101M*3+0.15=3.453
ok "tzmoney total matches hand calc" 'python3 -c "import json,sys;d=json.loads(sys.argv[1]);assert abs(d[\"total\"]-0.828)<0.001 and abs(d[\"without_cache\"]-3.453)<0.001 and d[\"saved\"]>2.6" "$M"'
ok "tzmoney prints split line" 'python3 "$Z/bin/tzmoney.py" "$T/u.jsonl" | grep -q "cache reads"'
# wiring: tz-guard UserPromptSubmit shows the cold-cache nudge once, then stays quiet
python3 - "$T/cold.jsonl" <<'PY'
import json,sys
json.dump({"timestamp":"2020-01-01T00:00:00Z","message":{"usage":{"input_tokens":1,"cache_read_input_tokens":90000,"cache_creation_input_tokens":0}}},open(sys.argv[1],'w'))
PY
G(){ echo "{\"hook_event_name\":\"UserPromptSubmit\",\"prompt\":\"hi\",\"session_id\":\"w1\",\"transcript_path\":\"$T/cold.jsonl\"}" > "$T/ev.json"; CLAUDE_PLUGIN_ROOT="$Z" python3 "$Z/bin/tz-guard.py" < "$T/ev.json"; }
ok "guard wiring: cold cache nudge appears" '[[ "$(G)" == *"cache is cold"* ]]'
ok "guard wiring: nudge not repeated" '[[ "$(G)" != *"cache is cold"* ]]'
ok "statusline: warm from expires_at" '[[ "$(echo "{\"prompt_cache\":{\"warm\":true,\"expires_at\":\"2999-01-01T00:00:00Z\"}}" | python3 "$Z/bin/tzcache.py" --statusline)" == "cache warm"* ]]'
ok "statusline: cold shows re-send size" '[[ "$(echo "{\"prompt_cache\":{\"warm\":false,\"recache_tokens_if_cold\":120000}}" | python3 "$Z/bin/tzcache.py" --statusline)" == *"120k"* ]]'
ok "statusline: missing field is silent" '[ -z "$(echo "{}" | python3 "$Z/bin/tzcache.py" --statusline)" ]'
rm -rf "$T"; echo "tzscripts: pass $P fail $F"; [ $F = 0 ]
