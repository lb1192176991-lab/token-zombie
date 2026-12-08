# Part 4: setup and lean agent (2026-12-08)
See docs/absorb/p4.md for the interfaces, shared-file requests and benchmark table.

| Command (after integration) | What | Changes files? |
|---|---|---|
| `recommend [DIR] [--json]` (module: `python3 bin/tzcapabilitiesrec.py`) | Reads project files, keeps installed skills that match, lists skills to park (`tz ondemand off`), lists configured MCP servers. Protected essentials are never listed for parking. | No |
| `minimal [--check "TASK"]` | Prints a short one-tool prompt (about 50 words). `--check` says whether a task fits (<= 25 words, no broad words). | No |
| `cleanrules on|off` | Copies or removes the opt-in clean-code skill in ~/.claude/skills. Only its own folder is touched. | Yes, only on request |
| `web snap URL [--all] [--max N] [--fresh]` | Compact page map with refs e1, e2...; no script/style; input values never printed. | No |

Limits:
- The minimal profile is text to paste. The host still loads its own tools and prompt, so TZ cannot remove tools by itself.
- The recommender uses word overlap (heuristic). MCP servers are listed, not costed.
- `web snap` does not run JavaScript.
