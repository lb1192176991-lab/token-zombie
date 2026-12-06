---
name: tz-delegate
description: Model delegation. Opus decides and plans, Sonnet executes, Haiku takes repeated or bulk work, advisor only for hard steps. Use when starting a build, splitting a task, or when usage is high.
license: MIT
---
# tz-delegate
Own wording. Rule text is also printed by `tz delegate`.
1. Plan once on the top model: goal, files, steps, done-check per step. Short; no code yet.
2. Sonnet executes each step from that plan (Agent with model sonnet, or switch model for the build).
3. Haiku for repeated or bulk work: search, read many files, renames, formatting, log scans, one-file edits with a clear pattern.
4. Advisor only for a hard step: a design choice between approaches, the same error twice, or before declaring a big task done. Never for small edits or lookups.
5. Every delegated brief names the files, the goal and the check that proves it done. Say what the worker must NOT touch.
6. The planner reads the result (diff, test output), not the worker's claim. Re-plan on the top model only when a step fails twice.
7. Never delegate security, data-deletion or other irreversible decisions to a cheaper model.
8. No subagent per task type (use a skill) and no subagent that spawns subagents; see tz-agent-design.
9. Before adding or removing a subagent, score the same fixed task set with and without it (measure); merge subagents that always run together; fold a subagent into a skill + tools one at a time, re-score after each, keep only what holds. Source: anthropics/single-agent-loop-kit (Apache-2.0), own words.
Pair with `tz split` (independent parts) and `tz route` (model advice). Savings are unmeasured until `tz ab` is run.
