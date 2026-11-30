#!/bin/bash
# tzgraph: build once, refresh changed files only, query, reuse-first dup check (no LLM, no network)
Z="$(cd "$(dirname "$0")/.." && pwd)"; P=0; F=0
ok(){ if eval "$2" >/dev/null 2>&1; then P=$((P+1)); else F=$((F+1)); echo "FAIL: $1"; fi; }
T=$(mktemp -d); export TZ_HOME="$T/h"; mkdir -p "$T/p/pkg"; cd "$T/p"
printf 'def alpha_widget():\n    pass\nclass Gadget:\n    def run(self): pass\n' > pkg/a.py; printf 'import a\ndef use(): pass\n' > pkg/b.py
g(){ python3 "$Z/bin/tzgraph.py" "$@"; }
ok "first build parses all" '[[ "$(g build .)" == "map: 2 changed, 2 files"* ]]'
ok "second build parses none" '[[ "$(g refresh .)" == "map: 0 changed, 2 files"* ]]'
sleep 1.1; printf 'def beta_thing():\n    pass\n' >> pkg/a.py
ok "edit re-parses only that file" '[[ "$(g refresh .)" == "map: 1 changed, 2 files"* ]]'
ok "query finds new def + importer" '[[ "$(g q beta)" == *"pkg/a.py: beta_thing  <- pkg/b.py"* ]]'
ok "dup flags an existing name" '[[ "$(g dup alpha_widget)" == *"already defined in pkg/a.py"* ]]'
ok "dup: new name is clean" '[[ "$(g dup brand_new)" == "no existing"* ]]'
rm pkg/b.py; ok "deleted file dropped" '[[ "$(g refresh .)" == "map: 1 changed, 1 files"* ]]'
echo "graph: pass $P fail $F"; [ $F = 0 ]
