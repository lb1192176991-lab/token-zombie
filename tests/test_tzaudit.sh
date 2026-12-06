#!/bin/bash
# tzskillaudit, tzhookcap, tzhandoffcheck, tzlogchain: report-only by default, opt-in apply, tamper detection.
Z="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; pass=0; fail=0; B="$Z/bin"
ok() { if eval "$2"; then pass=$((pass+1)); else fail=$((fail+1)); echo "FAIL: $1"; fi; }
# skillaudit
mkdir -p "$T/p/skills/a" "$T/p/skills/b"
printf -- '---\nname: a\ndescription: %s\n---\nbody\n' "$(python3 -c 'print("x "*800)')" > "$T/p/skills/a/SKILL.md"
printf -- '---\nname: b\ndescription: short one\n---\nbody\n' > "$T/p/skills/b/SKILL.md"
O=$(python3 "$B/tzskillaudit.py" --root "$T/p")
ok "skill over cap flagged" "echo \"\$O\" | grep -q 'over cap (1536): a'"
ok "skill words counted" "echo \"\$O\" | grep -q 'always-loaded words: 804'"
cp "$T/p/skills/b/SKILL.md" "$T/b.bak"
python3 "$B/tzskillaudit.py" --root "$T/p" --hide b >/dev/null
ok "no apply = no change" "cmp -s $T/b.bak $T/p/skills/b/SKILL.md"
python3 "$B/tzskillaudit.py" --root "$T/p" --hide b --apply >/dev/null
ok "apply hides" "grep -q 'disable-model-invocation: true' $T/p/skills/b/SKILL.md"
ok "skill off switch" "TZ_FEAT_SKILLAUDIT=0 python3 $B/tzskillaudit.py --root $T/p | grep -q off"
# hookcap
mkdir -p "$T/h/hooks" "$T/h/bin"
printf 'print("x")\n' > "$T/h/bin/loud.py"; printf 'import sys\nprint("x"[:100])\n' > "$T/h/bin/quiet.py"
cat > "$T/h/hooks/hooks.json" <<'J'
{"hooks":{"Stop":[{"hooks":[{"type":"command","command":"python3 \"${CLAUDE_PLUGIN_ROOT}/bin/loud.py\""}]},
{"hooks":[{"type":"command","command":"python3 \"${CLAUDE_PLUGIN_ROOT}/bin/quiet.py\""}]},
{"hooks":[{"type":"command","command":"sh \"${CLAUDE_PLUGIN_ROOT}/../evil.sh\""}]}]}}
J
O=$(python3 "$B/tzhookcap.py" --root "$T/h"); rc=$?
ok "loud script flagged" "echo \"\$O\" | grep -q 'output-risk.*loud.py'"
ok "capped script clean" "! echo \"\$O\" | grep -q quiet.py"
ok "../ flagged" "echo \"\$O\" | grep -q 'outside-root'"
ok "exit 1 on findings" "[ $rc = 1 ]"
ok "stdin over 10k" "python3 -c 'print(\"a\"*10001)' | python3 $B/tzhookcap.py --stdin | grep -q spilled"
ok "stdin small" "echo hi | python3 $B/tzhookcap.py --stdin | grep -q ok"
ok "real plugin has no ../" "! python3 $B/tzhookcap.py --root $Z | grep -q outside-root"
# handoffcheck
python3 -c 'print("\n".join("line %d"%i for i in range(50)))' > "$T/ho.md"; cp "$T/ho.md" "$T/ho.bak"
O=$(python3 "$B/tzhandoffcheck.py" "$T/ho.md"); rc=$?
ok "long flagged, rc1" "[ $rc = 1 ] && echo \"\$O\" | grep -q 'too long'"
ok "no apply = untouched" "cmp -s $T/ho.md $T/ho.bak"
python3 "$B/tzhandoffcheck.py" "$T/ho.md" --apply | grep -q 'handoff too long, trimmed'
ok "apply trims to 30 + digest" "[ \$(wc -l < $T/ho.md) -eq 31 ] && tail -1 $T/ho.md | grep -q tz-digest"
ok "verify ok" "python3 $B/tzhandoffcheck.py $T/ho.md --verify | grep -q 'digest ok'"
sed -i.x 's/line 3$/line X/' "$T/ho.md"
ok "verify detects edit" "! python3 $B/tzhandoffcheck.py $T/ho.md --verify"
printf 'short\n' > "$T/s.md"
ok "short ok" "python3 $B/tzhandoffcheck.py $T/s.md | grep -q 'handoff ok'"
# logchain
L="$T/auto.log"
for i in 1 2 3; do python3 "$B/tzlogchain.py" append "$L" "event $i a|b" >/dev/null; done
ok "chain verifies" "python3 $B/tzlogchain.py verify $L | grep -q 'chain ok'"
cp "$L" "$T/l.bak"; sed -i.x '2s/event 2/event 9/' "$L"
ok "edit detected at 2" "python3 $B/tzlogchain.py verify $L | grep -q 'BROKEN at line 2'"
cp "$T/l.bak" "$L"; sed -i.x '2d' "$L"
ok "deleted line detected" "! python3 $B/tzlogchain.py verify $L"
ok "missing file ok" "python3 $B/tzlogchain.py verify $T/none.log | grep -q 'chain ok'"
echo "pass $pass fail $fail"; [ $fail = 0 ]
