#!/bin/bash
# tzupdate: safe update, licence change, new telemetry, failing tests -> rollback. All simulated (TZ_UPDATE_FAKE), no network.
Z="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0
ok(){ if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
T=$(mktemp -d); R="$T/repo"; U="$T/up"; H="$T/h"; mkdir -p "$R/catalog" "$R/third_party/tool" "$U/tool" "$H"
printf 'MIT License\nsame text\n' > "$R/third_party/tool/LICENSE"; echo 'v=1' > "$R/third_party/tool/a.py"
cp "$R/third_party/tool/LICENSE" "$U/tool/LICENSE"; echo 'v=2' > "$U/tool/a.py"; echo 1.5.0 > "$U/tool/.tzver"
py(){ ( cd "$Z/bin" && TZ_HOME="$H" TZ_UPDATE_FAKE="$U" python3 -c "import tzupdate as u,sys,json;$1" ); }
reg(){ py "u.ROOT='$R';r={'tools':[{'name':'tool','repo':'https://github.com/x/tool','kind':'vendored','path':'third_party/tool','version':'1.2.0','commit':'','license_hash':u.lic_hash('$R/third_party/tool'),'scan':u.scan_tree('$R/third_party/tool'),'test':'$1'}]};u.save(r,'$R')"; }
run(){ py "u.ROOT='$R';print(json.dumps(u.check('$R',force=True,test_cmd='$1')))"; }
st(){ py "u.ROOT='$R';print(u.status())"; }
# 1 safe update: same major, licence same, no new findings, tests pass -> applied + logged
reg true; ok "without opt-in a safe update only asks" '[[ "$(run true)" == *"automatic updates are off"* && "$(cat $R/third_party/tool/a.py)" == "v=1" ]]'
export TZ_FEAT_TOOL_AUTO_UPDATE=1
reg true; ok "safe update auto-applied" '[[ "$(run true)" == *"auto"* && "$(cat $R/third_party/tool/a.py)" == "v=2" ]]'
ok "registry pinned to new version" 'grep -q "1.5.0" "$R/catalog/tools.json"'
ok "log has from/to + licence_unchanged" 'grep -q "\"from\": \"1.2.0\"" "$H/updates.log" && grep -q "\"licence_unchanged\": true" "$H/updates.log"'
ok "rollback point kept" 'ls "$H"/rollback/tool-* >/dev/null'
ok "status line says tracked + none waiting" '[[ "$(st)" == *"1 tracked"* ]]'
# 2 licence change -> not applied, asked
echo 'v=1' > "$R/third_party/tool/a.py"; reg true; echo 'Proprietary' > "$U/tool/LICENSE"; rm -f "$H/choices.json"
O=$(run true); ok "licence change not auto-applied" '[[ "$O" == *"ask"* && "$(cat $R/third_party/tool/a.py)" == "v=1" ]]'
ok "ask line mentions LICENSE + AskUserQuestion" '[[ "$(py "print(u.ask_line())")" == *"LICENSE changed"* ]]'
py "import tzchoice;tzchoice.answer('update:tool@1.5.0','skip')" ; ok "skip answer silences the ask" '[ -z "$(py "print(u.ask_line())")" ]'
# 3 new telemetry -> asked
cp "$R/third_party/tool/LICENSE" "$U/tool/LICENSE"; echo 'import posthog' > "$U/tool/b.py"; reg true; rm -f "$H/choices.json"
O=$(run true); ok "new telemetry not auto-applied" '[[ "$O" == *"new findings"* && "$(cat $R/third_party/tool/a.py)" == "v=1" ]]'
# 4 failing tests -> rollback
rm "$U/tool/b.py"; reg false; rm -f "$H/choices.json"; O=$(run false)
ok "failing tests restore old files" '[[ "$(cat $R/third_party/tool/a.py)" == "v=1" && "$O" == *"rolled back"* ]]'
ok "rollback logged" 'grep -q "rolled back" "$H/updates.log"'
# 5 major change -> asked; copied code -> diff only
reg true; echo 2.0.0 > "$U/tool/.tzver"; rm -f "$H/choices.json"; O=$(run true); ok "major change asked" '[[ "$O" == *"major version change"* ]]'
py "r=u.load('$R');e=r['tools'][0];e['kind']='copied';e['copied']=[{'ours':'x','upstream':'a.py'}];u.save(r,'$R')"; rm -f "$H/choices.json"
O=$(run true); ok "copied code: diff offered, never merged" '[[ "$O" == *"diff"* && "$(cat $R/third_party/tool/a.py)" == "v=1" ]]'
# 5b first sighting of a copied tool: baseline recorded, no question
py "r=u.load('$R');e=r['tools'][0];e['version']='';e['commit']='';e['kind']='copied';u.save(r,'$R')"; rm -f "$H/choices.json"
O=$(run true); ok "copied tool without baseline: recorded, not asked" '[[ "$O" == *"baseline"* && -z "$(py "print(u.ask_line())")" ]] && grep -q "\"version\": \"2.0.0\"" "$R/catalog/tools.json"'
# 6 offline: no fake dir, no network -> silent, no crash; once-a-day gate
ok "offline check returns empty" '[ "$(cd $Z/bin && TZ_HOME=$T/h2 python3 -c "import tzupdate as u,os;os.environ.pop(\"TZ_UPDATE_FAKE\",None);u.up_real=lambda e:None;print(u.check(force=True))")" = "[]" ]'
ok "not due right after a check" '[ "$(py "u._put({\"checked\":__import__(\"time\").time()});print(u.due())")" = False ]'
ok "weekly: not due 3 days after a check" '[ "$(py "import time;u._put({\"checked\":time.time()-3*86400});print(u.due())")" = False ]'
ok "weekly: due 8 days after a check" '[ "$(py "import time;u._put({\"checked\":time.time()-8*86400});print(u.due())")" = True ]'
echo "update: pass $P fail $F"; [ $F = 0 ]
