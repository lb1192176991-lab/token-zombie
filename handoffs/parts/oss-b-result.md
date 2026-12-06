# oss-b result (2026-12-06). TESTS WRITTEN, NOT RUN (owner rule); only `py_compile` and `bash -n` done. No push.

## Licences (verified with `gh api repos/R/license`)
| tool | repo | licence | decision |
|---|---|---|---|
| Graphify | Graphify-Labs/graphify | Apache-2.0 (+LICENSE-MIT kept) | installed (venv), adapter allow-list |
| gortex | zzet/gortex | Apache-2.0 | binary installed, adapter allow-list; needs a daemon YOU start |
| tokensave | tokensave-dev/tokensave-cli (old aovestdipaperino/tokensave redirects) | MIT | installed, telemetry forced off |
| claude-mem | thedotmack/claude-mem | Apache-2.0 | NOT wired (daemon + LLM cost + telemetry); doc only |
| planning-with-files | OthmanAdi/planning-with-files | MIT | templates + check-complete.sh vendored unmodified; adapter `tzoss_mem.py` |
| ECC | affaan-m/ECC | MIT | studied, no code ported (see ideas) |
| ripwire | redhat-et/ripwire | Apache-2.0 | binary installed; `map` + how-to-search paragraph |
| context-mode, serena | no licence | clean-room `tzoss_contextmode.py`, `tzoss_symbols.py` (README/idea only, no code copied) |

## Audit findings (grep of source for telemetry/network/daemons; not a full line-by-line read)
- tokensave: uploads a daily tokens-saved counter to tokensave-counter.enzinol.workers.dev unless `TOKENSAVE_TELEMETRY=off` or `DO_NOT_TRACK=1`; also version checks (`TOKENSAVE_UPDATE_CHECK`). Adapter always sets all three. `install`/`serve` (agent integration, MCP) refused.
- graphify: no telemetry; prints app.graphify.com signup links; query log off by default; `update` is AST-only (no LLM), `label`/`add`/`install`/`watch` refused by adapter.
- gortex: official installer is `curl | sh` (not used; release binary used, sha256 from checksums.txt matched). Daemon/MCP not started by adapter.
- claude-mem: localhost:37777 worker, LLM compression, setup-flow telemetry events, cmem.ai cloud sync. Rejected as wired feature.
- ripwire: zero-dep C++ CLI, no network found in src; its hooks/*.sh and the pwf hooks were NOT read in depth. Not enabled.
- Installed files: ~/.local/share/tz-oss/bin/{tokensave 7.19.1, gortex 0.64.12, ripwire 0.7.1}, ~/.local/share/tz-oss/graphify-venv. Not on PATH, nothing written to ~/.claude. Existing ~/.local/bin/claude-mem is not mine, untouched.
- Not smoke-tested on a repo (owner rule); only `--help`/`--version` started OK (ripwire, tokensave, graphify, gortex).

## What each adds vs bin/tzgraph.py / bin/tzmem.py (read only)
- tzgraph = mtime-incremental file map (defs + importers, py/js/ts/sh), no call graph, no ranking. Graphify adds call graph, callers/callees/chain/importers/tests/cycles/god-nodes (AST, no LLM). gortex adds 257 languages, clones, blast radius, flow tracing (daemon). tokensave adds 34-language semantic graph + `grep` with index facts. ripwire adds PageRank-ranked symbol map under a token budget (`--max-tokens`) and a task lens (`--for`).
- tzmem = FTS search over handoffs/docs. planning-with-files adds an in-repo plan trio (task_plan/findings/progress) and a completion gate; claude-mem would add auto-captured memory (rejected, cost).
- Gaps fed to new clean-room modules: context-mode idea (large output out of chat, search later) -> `tzoss_contextmode.py`; serena idea (symbol-level read/edit) -> `tzoss_symbols.py`.
- ECC ideas to port later, small: phase-gated hook docs, `config-health` scan (scripts/config-health.py), memory-persistence hook README. Nothing ported now.

## Files
bin/tzoss_graph.py, bin/tzoss_mem.py, bin/tzoss_contextmode.py, bin/tzoss_symbols.py, tests/test_oss_b.sh, third_party/{graphify,gortex,tokensave,claude-mem,planning-with-files,ecc,ripwire}/ (LICENSE/NOTICE/README + UPSTREAM.md with url+commit; full source not vendored for size).

## Usage
`python3 bin/tzoss_graph.py status|run TOOL ARGS|map [DIR] [N]|howto` · `tzoss_mem.py init|status|gate|claude-mem` · `tzoss_contextmode.py run [--max N] -- CMD | put | search ID WORDS | show ID A B | list | purge` · `tzoss_symbols.py outline|find|body|refs|replace|insert-after [--apply]`.
All OFF by default: no hook, MCP tool, daemon or model-visible text. Wiring (parent, optional): add `tz oss graph|mem|ctx|sym` dispatch in bin/tz pointing at these files; add to tests/run_all.sh `bash tests/test_oss_b.sh`.

## NOTICE lines to add (parent edits NOTICE)
- Graphify (Graphify-Labs/graphify), Apache-2.0, Copyright 2026 Safi Shamsi and contributors; third_party/graphify/ (LICENSE, LICENSE-MIT, NOTICE).
- gortex (zzet/gortex), Apache-2.0, Copyright 2024-2026 Andrey Kumanyaev; third_party/gortex/.
- tokensave (tokensave-dev/tokensave-cli), MIT; third_party/tokensave/.
- Claude-Mem (thedotmack/claude-mem), Apache-2.0, Copyright 2026 Alex Newman; third_party/claude-mem/ (reference only, not run).
- planning-with-files (OthmanAdi), MIT; templates and check-complete.sh used unmodified; third_party/planning-with-files/.
- ECC (affaan-m/ECC), MIT; third_party/ecc/ (reference only).
- ripwire (redhat-et/ripwire), Apache-2.0; third_party/ripwire/.
- context-mode, serena: no licence; nothing copied, clean-room only.

## Not checked
Real behaviour of all four adapters and the tool CLIs on a repo; ripwire/pwf hook scripts; gortex daemon behaviour; whether gortex binary phones home at runtime (grep only).
