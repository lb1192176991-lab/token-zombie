# TZ absorb integration notes

## Memory stores
Unified 2026-12-08: `bin/tzremember.py` (`handoffs/memory/<slug>.md`, `tz note remember|recall`) is the single write store.
`tzhandoff` facts (`handoff --remember`, `task-wrap --remember`) and `tz do remember` captures write there; `tz learn capture`
also writes a pointer note. Old data stays readable through `tzremember.recall`/`facts`: `handoffs/MASTER.md`,
`handoffs/capture/*.md`, `docs/solutions/*.md`, tzfacts learned failure facts. Not merged: tzfacts keeps its scored state
(it decides what is injected), tzcompound keeps its full learning docs and its own `tz learn recall`.
Earlier list (before the merge):
- `handoffs/memory/<slug>.md` via `bin/tzremember.py` (P5 remember/recall)
- `lessons.jsonl` beside the measure file via `bin/tzvariants.py` (old; still written and readable with `lessons()`)
- `bin/tzcompound.py` lessons (compounding learnings loop)
- `bin/tzfacts.py` facts (recurring failures, shown at session start)
- `bin/tzobs.py` session observations
- `bin/tzmem.py` and `bin/tzmemsearch.py` full-text indexes over Markdown
- `routing.jsonl` (tzroute) and `measure.jsonl` (tzmeasure) decision/run records
