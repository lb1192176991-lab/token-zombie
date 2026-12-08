# TOKEN ZOMBIE Roadmap

Last reviewed: **2026-12-08**. This is the one public roadmap. It merges the still-true parts of the internal build log [MASTER-BUILD-ROADMAP.md](MASTER-BUILD-ROADMAP.md) (2026-11-24) and the 2026-12-08 compatibility and community audit. Status words: **shipped** = code and tests in this repo; **open** = not built; **owner-only** = needs the owner's own paid or plan usage, or a live host session.

Nothing here is a promise. End-to-end savings (same task with and without TZ) are not measured yet, so no total saving is claimed; see [Measured, not promised](../README.md#measured-not-promised).

## Now (next few weeks)

| Item | Why | Status | Help wanted |
|---|---|---|---|
| Fix stale compatibility claims ([COMPAT.md](COMPAT.md)) | Codex now has hooks; TZ's `tz_*` tools are not MCP | done 2026-12-08 | no |
| Cursor rules file gets `.mdc` front matter (`alwaysApply: true`) | Per Cursor docs a rule with no front matter loads only when @-mentioned | open | **yes** (small, offline test) |
| Strip Claude-only text from non-Claude rules (`tz adapters --rules`) | Codex/Cursor/Gemini copies mention `~/.claude/...` and `/compact` | open | **yes** |
| Codex usage parser reads the model from `session_meta` | Model shows `-` on Codex Desktop logs | open | **yes** |
| Safety guard: fail closed on argv-list commands | A list-shaped `command` passes the guard silently today (local fixture) | open | **yes** |
| SECURITY.md: update check is weekly and off by default (not "daily") | Stale text | open | **yes** |
| Compatibility-report issue form (`.github/ISSUE_TEMPLATE/`) | Structured host reports | open | **yes** |
| Date the v2.4.0 CHANGELOG entry; move `## Unreleased` above releases | Order and dates | open | yes |

## Next

| Item | Why | Status | Help wanted |
|---|---|---|---|
| `tz trim` CLI (stdin in, trimmed text + recall id out) | Host-neutral base for every non-Claude adapter; reuses `bin/tzout.py` | open | **yes** |
| stdio MCP server for the 9 `tz_*` tools | Gives recall/map/checkpoint to any MCP host; can be tested offline over a pipe. Cannot give auto-trim, warnings or the guard (MCP has no hook for that) | open | yes |
| Codex hook install (guard + warnings + handoff on Stop) | Codex hook events follow Claude Code's shape (Codex docs). Must disable or map the trimmer: Codex does not document `updatedToolOutput`. Codex asks the user to trust new hooks | open; live Codex session **UNTESTED** | yes (fixture tests); live run owner-only |
| Guard for Gemini `run_shell_command` and Cursor `Shell` | The guard matches only the tool name `Bash` today | open | **yes** |
| OpenCode adapter (rules via AGENTS.md; later a TS plugin) | No OpenCode adapter exists; its plugin API is partly experimental | open | yes |
| Uninstall section: what `/plugin uninstall` removes and what stays | Not verified yet; must be checked in a throwaway HOME | open | **yes** |
| Real end-to-end A/B trial (same tasks, with and without TZ, quality checks) | The only way to claim a total saving | open | owner-only (spends usage) |

## Later (from the 2026-11-24 build log, still open)

| Item | Status | Help wanted |
|---|---|---|
| Parallel worktree coordination (A9) | listed open 2026-11-24, not re-checked since | ask first |
| Tree-sitter symbol map with regex fallback (B5) | open | ask first |
| JS/TS public-API drift check (Python only today) | open | yes |
| Gate runs real lint / type / audit tools (only stub-tested today) | partial | yes |
| Local models beyond one tested model (Qwen3-4B on llama-server) | partial | yes |
| Semantic/vector retrieval, only if keyword retrieval proves too weak | idea | no |
| AST-aware compression for languages beyond Python | idea | ask first |

## Shipped (code and tests in this repo)

Output trimming with full text kept for `tz recall`; safety guard for risky commands and secret-file reads; context-size and cache warnings; handoff notes, checkpoints and resume; local SQLite ledger with MEASURED / EST labels; `tz gain`; `tz do` entry point; Python AST skeletons; optional open-source tools (all off by default). Claude Code integration was verified live on 2026-11-24. Details: [CHANGELOG](../CHANGELOG.md), [All features](ALL-FEATURES.md).

## Compatibility

Claude Code is the only tested host. Other hosts get a generated rules file and are experimental; Codex usage reading is real. See [Compatibility](COMPAT.md).

## Deliberately out of scope

A nine-tab UI; a clone of RTK or a replacement for Claude-Mem; automatic agent spawning; vector memory before keyword retrieval shows a real limit; lossy source-code compression; blocking developer tools only to save tokens; any paid product or tier.

## How to help

Pick a row marked **yes**, comment on its issue (or open one), and follow [CONTRIBUTING](../.github/CONTRIBUTING.md). Every fix needs a test that runs offline with a fake HOME. "Ask first" means open an issue before writing code.

## How items move

An item becomes **shipped** only when code and tests support it. Host-dependent behaviour stays UNTESTED until someone runs that host. Savings claims need a real A/B trial with quality checks.
