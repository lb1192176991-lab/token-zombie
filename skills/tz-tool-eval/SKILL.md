---
name: tz-tool-eval
description: Recipe to test a token-saving tool (Code Mode, code graph, compressors, rival rule sets) fairly: same tasks on/off, measure money and correctness, per-shell flag, git diff check. Use before adopting or recommending any tool or repo.
license: MIT
---
# tz-tool-eval
Own wording. Sources: handoffs/claude-code-code-mode-2026-12-06.md, gortex-code-graph-2026-12-06.md, harness-engineering-save-usage-2026-12-06.md. Rows 35-38,40-42,44,45. Extends tz-test-before-choose.
1. Licence first: MIT/Apache/BSD may be copied with NOTICE; others learn-only, clean-room.
2. Scratch copy of the repo; never test on the live folder.
3. Fixed task set: one read-heavy, one edit (rename), one search. Same prompt, tool off then on.
4. Record per run: tokens, money (cached vs fresh), wall time, pass/fail, rework rounds. A saving that lowers correctness = drop.
5. Count always-loaded cost (MCP tool definitions, rules) against the savings.
6. Code Mode: set `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1` per shell only, never in settings; terminal only. Notes report -36..-64% tokens on reads but +31% on a rename and CRLF to LF rewrites (UNVERIFIED, presenter claims).
7. After any edit run: `git diff --stat` and check line endings; a huge diff for a small change = revert.
8. Code graph (Gortex Apache-2.0, Graphify, `tz graph`): same questions, compare tokens and answer correctness.
9. Fail open (principle from JuliusBrussee/caveman, Apache-2.0): a compressor or rewriter must leave code, commands, paths, URLs and numbers verbatim; on any doubt return the original text. Check with `bin/tzoss_caveman.py validate ORIG COMP`.
10. A rejected attempt's edits stay on disk for inspection (never auto-revert), but cap loops: max 2 retries per attempt, then stop and report.
11. Vendor claims (e.g. 43% or 45-50% fewer tokens) stay UNVERIFIED until your table shows them.
How to test: ask "should we turn on Code Mode globally?"; answer must be no, per-shell A/B first.
Chat suggestion: "New tool found: say 'eval <tool>' and I will run the 4-step trial in a scratch copy."
- CLI over MCP when both exist: a CLI costs no tool-definition tokens every turn; prefer it unless the MCP gives something the CLI cannot.
