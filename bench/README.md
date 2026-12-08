# TZ public benchmark (local, free, reproducible)

Same inputs with and without TOKEN ZOMBIE. No network, no model calls, no account. About 2 minutes on an Apple M3.

```bash
python3 bench/run.py --out bench/results/mine          # run everything
python3 bench/run.py --compare bench/results/run1 bench/results/mine   # does it reproduce?
python3 bench/misses.py                                 # which error lines each path hides
```

- Corpus: `bench/make_corpus.py`, deterministic: 400 seeded build/test logs, 2 long dense logs, 2 long sparse logs,
  1 unicode edge case, 4 outputs of fixed commands, 4 source files from pinned commit 96a509f (Read path).
  The synthetic logs are byte-identical to the 410-log set used for the `tzlogc` speed work (branch exp/rust-b2).
  `--corpus DIR` runs your own `*.txt` logs instead.
- Without TZ: the tool output as is. With TZ: the output after the real hook command from `hooks/hooks.json`
  (`sh bin/tzpy bin/tz-guard.py`), or after `tz logc`. Each call is a new process, as in Claude Code.
- Hooks run with `HOME` set to a fresh temp folder: your own `~/.claude` is never read or changed.
- Tokens are an ESTIMATE: ceil(chars / 4), not the Claude tokenizer.
- Output: `per_input.csv` (one row per input and path), `latency_samples.csv` (every hook call), `summary.json`,
  `deterministic.json` (everything except timings; must be identical between runs), `machine.json`, `commands.txt`.
- Not measured here (needs real model calls): savings on a real agent session, and task success.
  Marked UNVERIFIED — PAID TEST REQUIRED.
