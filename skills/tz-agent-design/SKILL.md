---
name: tz-agent-design
description: Agent design rules: one main agent plus skills by default; subagent only for bulk reading, parallel throwaway work, tool conflict or an independent reviewer; no subagent chains. Use when adding or auditing agents, or before spawning one.
license: MIT
---
# tz-agent-design
Own wording. Sources: handoffs/subagent-principles-2026-12-06.md, harness-engineering-save-usage-2026-12-06.md. Rows 11,12,29-31,34,63,68,69. Extends tz-delegate (model split stays there).
1. Default: one agent plus skills (short description always loaded, full text only on use). One workflow per real task, not one agent per task type.
2. A subagent is worth it only for: reading much that would bloat context, parallel work that is thrown away, a tool conflict, or an independent reviewer.
3. No subagent starts a subagent (quota trap).
4. Audit: list every TZ agent; mark keep (one-line reason) or fold into a skill. Compare tokens and result on 3 real tasks before deleting.
5. Repeated task (done 2+ times)? Write a short skill; keep the description one line and non-overlapping; delete it when the model does the task unaided after a new release.
6. Prefer a CLI over an MCP server when both exist; tool definitions cost every message. With 30+ tools, load by tool search.
7. UNVERIFIED: planner and doer should be one agent. This conflicts with tz-delegate's plan-then-execute split; measure on 10 tasks before changing either.
8. UNVERIFIED: Projects/orchestrated threads (beta) and the single-agent-loop-kit; check availability first.
How to test: ask "should I make a subagent for each file type?"; the answer must say no, use a skill, name the 4 valid reasons.
Chat suggestion: "Two agents overlap: say 'fold agents' and I will list which to merge."
- Advisor use: hard steps only (design choice, same error twice, before done on a big task).
- Golden tasks: keep 10 golden tasks, repeat each run several times and report the tasks that flipped (pass to fail or back) rather than one average.
