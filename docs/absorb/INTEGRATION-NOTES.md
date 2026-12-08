# TZ absorb integration notes

## Memory stores (duplicates, not merged)
- `handoffs/memory/<slug>.md` via `bin/tzremember.py` (P5 remember/recall)
- `lessons.jsonl` beside the measure file via `bin/tzvariants.py` (old; still written and readable with `lessons()`)
- `bin/tzcompound.py` lessons (compounding learnings loop)
- `bin/tzfacts.py` facts (recurring failures, shown at session start)
- `bin/tzobs.py` session observations
- `bin/tzmem.py` and `bin/tzmemsearch.py` full-text indexes over Markdown
- `routing.jsonl` (tzroute) and `measure.jsonl` (tzmeasure) decision/run records
