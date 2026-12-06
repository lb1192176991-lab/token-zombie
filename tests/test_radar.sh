#!/bin/bash
# tzradar with a fake gh: first run, no change, new release, licence change to non-permissive
R="$(cd "$(dirname "$0")/.." && pwd)"; T=$(mktemp -d); P=0; F=0
cat > $T/fake.sh <<'F'
#!/bin/sh
# usage: fake.sh api PATH ; reads $FAKE_TAG $FAKE_LIC
case "$2" in
 repos/*/releases/latest) echo "{\"tag_name\":\"$FAKE_TAG\",\"body\":\"adds hooks support\"}";;
 repos/*) echo "{\"pushed_at\":\"2026-12-01T00:00:00Z\",\"license\":{\"spdx_id\":\"$FAKE_LIC\"}}";;
esac
F
chmod +x $T/fake.sh; echo '[{"repo":"a/b","keywords":["hook"]}]' > $T/w.json
run() { TZ_GH="$T/fake.sh" FAKE_TAG=$1 FAKE_LIC=$2 python3 "$R/bin/tzradar.py" --list $T/w.json --state $T/s.json; }
ck() { if echo "$2" | grep -q "$3"; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1 got: $2"; fi; }
ck first "$(run v1 MIT)" "first seen"
ck nochange "$(run v1 MIT)" "no changes"
ck release "$(run v2 MIT)" "new release v2 (mentions: hook)"
ck licence "$(run v2 GPL-3.0)" "STOP USING/COPYING"
ck noinstall "$(grep -cE 'pip install|npm install|brew install|git pull' $R/bin/tzradar.py)" "^0$"
rm -rf $T; echo "radar: pass $P fail $F"; [ $F = 0 ]
