#!/bin/bash
# Free local measure: tokens (chars/4, EST) of a typical code question answered by `grep -rn WORD` vs `tz graph q WORD`, on this repo.
Z="$(cd "$(dirname "$0")/.." && pwd)"; cd "$Z"; export TZ_HOME=$(mktemp -d); python3 bin/tzgraph.py build >/dev/null
a=0; b=0
for q in "choice ask" "paste block" "rtk filters" "handoff state" "licence hash"; do
  g=$(for w in $q; do grep -rn --include=*.py --include=*.sh --include=*.ts --include=*.tsx "$w" bin hooks tests; done | wc -c)
  m=$(python3 bin/tzgraph.py q $q | wc -c)
  echo "query '$q': grep ~$((g/4)) tok, graph ~$((m/4)) tok"; a=$((a+g)); b=$((b+m))
done
echo "TOTAL grep ~$((a/4)) tok vs graph ~$((b/4)) tok (EST chars/4; own queries on this repo only)"
