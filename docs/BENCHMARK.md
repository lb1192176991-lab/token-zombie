# TOKEN ZOMBIE benchmark: the same inputs with and without TZ

A local, free and reproducible benchmark. It runs no model, makes no network calls and needs no account.
It answers one question: when Claude Code gets a tool output, how much smaller is it after the TZ hooks,
how many real error lines survive, can the original be recalled exactly, and what does each hook cost in time,
CPU and memory?

**Not measured: end-to-end model token savings (needs real model inference, UNVERIFIED — PAID TEST REQUIRED).**
Task success with a real agent is not measured either. Every number below is about tool-output text and hook cost,
not about a bill or a model's token count.

## Rerun it (one command)

```bash
python3 bench/run.py --out bench/results/mine
```

It takes about 4 minutes on an Apple M3. Then check that your run reproduces ours, and see which error lines each path hides:

```bash
python3 bench/run.py --compare bench/results/run1 bench/results/mine
python3 bench/misses.py
```

`--compare` prints two checks: all rows identical, and all rows identical except the 4 `real_*` logs, which are
outputs of your local git and Python and can differ on another machine even when TZ behaves the same.
`--corpus DIR` runs your own folder of `*.txt` logs. Code and details: [`bench/`](../bench/README.md).

## What is measured

- **Inputs.** `bench/make_corpus.py` builds them, deterministically: 400 seeded synthetic build/test logs, 2 long dense
  logs (`syn_big_1201`, `syn_big_10000`), 2 long sparse logs (`sparse_1201`, `sparse_10000`), 1 unicode edge case, and
  4 outputs of fixed commands (`real_*`: a pinned `git log --stat`, two Python tracebacks, a shell loop). That is 409 logs.
  4 source files from a pinned commit are used for the Read path. 407 of the 409 logs are byte-identical to the
  log set used for the earlier `tzlogc` speed work; the 2 `sparse_*` logs are new.
- **Without TZ:** the tool output unchanged (no hook runs, so it costs nothing).
- **With TZ:** the output after the real hook command from `hooks/hooks.json` (`sh bin/tzpy bin/tz-guard.py`), given a
  PostToolUse payload shaped like Claude Code's, one new process per call. Also the explicit `tz logc FILE` command.
  Hooks run with `HOME` set to a fresh temp folder, so your own `~/.claude` is never read or changed.
- **Size:** characters in and out (MEASURED). Tokens are an ESTIMATE: ceil(chars / 4), not the Claude tokenizer.
- **Error lines kept:** an independent regex oracle (not TZ's own error detector) marks error lines such as `FAILED`,
  `panic:`, `Caused by:`, `segmentation fault`. Lines with the compiler flag `-Wno-error=` are excluded as a false
  positive. The headline counts every occurrence: a line that appears k times in the input and j times in the output
  counts min(k, j) kept. Counting distinct lines instead gives a higher number (shown in brackets) because a repeated
  line hidden in the middle looks kept when a copy survives in the head or tail.
- **Recall:** `tz recall <id>` output compared with the original, and the stored original file compared byte for byte.
- **Hook cost:** wall time, CPU time (`os.wait4` rusage of the hook process) and peak RSS, 8 cases × 100 interleaved
  rounds after 1 unrecorded warm-up round. Percentiles are nearest rank, `sorted(xs)[round(p * (n - 1))]`.
- **Reproducibility:** every field except timings goes to `deterministic.json`, which must be byte-identical between runs.

## Machine

Apple M3, 8 cores, 16 GiB, macOS 27.2.1 (arm64), Python 3.15.2. Code at commit `20bd251` (`bin/` and `hooks/` are
unchanged from `main` at `b90408d`; `git_dirty: true` in `machine.json` only means `bench/` was not committed yet).
Other programs were running: load average 5.15 at the start of run1 and 5.55 at the start of run2 (4.99 and 6.67 at the end).
2026-12-08, run1 243 s, run2 211 s.

## Results

Run1 and run2 have identical deterministic results (sha256 `72fc8846175c915f…`), so the table below is both runs.

| Path (409 logs unless noted) | changed | chars in → out | est. tokens in → out (ESTIMATE) | saved | median out/in when changed | error lines kept (every occurrence) | recall CLI exact | stored bytes exact |
|---|---|---|---|---|---|---|---|---|
| PostToolUse Bash hook (automatic, only > 12,000 chars) | 212 | 5,697,003 → 3,341,083 | 1,424,413 → 835,429 | 41.35% | 0.482 | 5,296 / 6,236 = 84.93% (distinct: 3,820 / 4,093 = 93.33%) | 81 / 212 | 212 / 212 |
| `tz logc FILE` (explicit) | 267 | 5,697,003 → 3,912,602 | 1,424,413 → 978,312 | 31.32% | 0.455 | 6,236 / 6,236 = 100% (distinct: 4,093 / 4,093) | 147 / 267 | 267 / 267 |
| PostToolUse Read hook (4 files) | 3 | 118,371 → 69,364 | 29,595 → 17,343 | 41.4% | 0.543 | n/a: keeps the head of a file by design | 3 / 3 | 3 / 3 |

"saved" is over all inputs of the path, including the ones it left unchanged.

Hook cost, 100 rounds per case (wall ms, P50 and P95; CPU is P50; RSS is the largest seen):

| Case | run1 P50 | run1 P95 | run2 P50 | run2 P95 | CPU P50 (run1) | peak RSS MiB |
|---|---|---|---|---|---|---|
| floor `sh -c :` | 6.3 | 10.3 | 6.1 | 10.4 | 4.0 | 2.3 |
| floor `python3 -c pass` | 20.4 | 31.4 | 19.0 | 30.1 | 17.2 | 12.7 |
| SessionStart `tz-start.py` | 206.0 | 312.1 | 187.4 | 270.1 | 155.7 | 23.1 |
| UserPromptSubmit `tz-guard` | 131.5 | 275.1 | 120.2 | 183.2 | 97.1 | 30.9 |
| PreToolUse Bash `tz-guard` | 93.3 | 163.4 | 81.4 | 119.5 | 60.0 | 25.6 |
| PostToolUse Bash small `tz-guard` | 102.6 | 166.8 | 92.0 | 158.3 | 69.9 | 25.7 |
| PostToolUse Bash 10,000 lines `tz-guard` | 236.4 | 397.2 | 226.2 | 328.6 | 201.8 | 33.5 |
| PostToolUse Bash small `te-hook` (third_party) | 107.7 | 165.4 | 100.8 | 154.3 | 82.5 | 27.1 |

Timings depend on the machine and its load: P50 moved 4–13% between these two runs, and P95 more. Read them as a
scale, not exact values. Per-input timings over 409 logs (run1 / run2): Bash hook P50 132.3 / 116.1 ms, P95 230.0 / 157.4 ms;
`tz logc` P50 79.7 / 69.2 ms, P95 129.5 / 97.1 ms.

ESTIMATE: two PostToolUse hooks run on every tool call; their P50 times added up are about 190–210 ms per call here.
Claude Code may run hooks in parallel, so the real added wait can be lower.

## What the benchmark found

1. **The automatic Bash trim hides real error lines.** Across the 212 logs it trims, the model does not see 940 error-line
   occurrences (273 distinct lines per input), for example `FAILED`, `panic:`, `Caused by:`. They can still be got back
   with `tz recall`. `tz logc` keeps all of them. Not fixed yet.
2. **`tz recall` is not byte-exact when the input has `\r`.** The stored file is always exact (212/212, 267/267), but
   recall reads it with universal newlines, so `\r` prints as `\n`. Every inexact recall has `\r` in its input (190 inputs
   have one); no input without `\r` failed. Not fixed yet.
3. **`tz logc` leaves 4 long logs unchanged** (`syn_big_1201`, `syn_big_10000`, `sparse_10000`, `real_gitlog`): their failure blocks would keep
   more than half the text, so it prints them as they are. Safe, but it saves nothing on them.

## Limits

- The synthetic logs come from one generator (about 90% noise lines). Real logs give different ratios, and 4 fixed
  command outputs is a small real sample. Use `--corpus` with your own logs.
- Tokens are chars / 4, not the Claude tokenizer.
- One machine (Apple M3, macOS), with other programs running. Linux and Windows not measured.
- Only output trimming, recall and hook cost are measured. Other TZ features (handoffs, budget, loop advice, tool
  pruning) save by changing what the agent does, which a replay of fixed inputs cannot see.

## Raw results

Committed under [`bench/results/run1/`](../bench/results/run1/) and [`bench/results/run2/`](../bench/results/run2/):
`per_input.csv` (one row per input and path), `latency_samples.csv` (every timed hook call), `summary.json`,
`deterministic.json`, `machine.json` (machine and load average) and `commands.txt` (exact command and hook environment).

## UNVERIFIED — PAID TEST REQUIRED

- End-to-end model token savings (real input, output and cache tokens in a real agent session).
- Task success with a real agent, with and without TZ.

These need real model inference, which this benchmark does not run. The planned A/B method is in
[BENCHMARK-METHOD.md](BENCHMARK-METHOD.md); no result from it is claimed here.
