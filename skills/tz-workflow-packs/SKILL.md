---
name: tz-workflow-packs
description: Two short workflow packs: everyday non-coding tasks (docs, email, files, research, slides) and the coding loop (check first, run, show output, fresh reviewer, diff check, handoff). Use at the start of a normal work task.
license: MIT
---
# tz-workflow-packs
Own wording. Sources: handoffs/BUILD-FROM-LINKS-2026-12-06.md items 13-15, five-rules-prove-the-work, hormozi-ai-lessons, slop-fighting-skills (2026-12-06). Rows 54-57.
Everyday pack
1. Ask first: should this task exist at all? Aim AI at the real bottleneck.
2. One task per chat, medium effort, output as a file or artifact.
3. Finish line plus check, e.g. every claim has a source link, numbers recomputed.
4. Writing: strike filler phrases and stock AI openers; check against the owner's own samples. UNVERIFIED: "5x better" claim.
5. Record outcome per task (did leads, views or money move?) beside tokens.
Coding pack
1. Write the check, build, run, show real output (see tz-prove-the-work).
2. One worktree or `/fork` per task; fresh-context reviewer before the human.
3. Stop hook blocks "done" until tests and format pass (exit 2, see tz-permissions).
4. After edits: `git diff --stat`; surprising size or line-ending changes = revert.
5. Remove AI clutter (dead code, restating comments) before commit.
6. End with a short handoff: done, left, next.
How to test: ask "write a project update email"; reply should name the finish line and a check before drafting.
Chat suggestion: "No finish line set: say 'goal: <result>' and I will add a check."
- Repeated tasks: if you do the same task a second time (twice), make it a skill or script instead of re-explaining it. Mine old sessions for repeated explanations (cleanupPeriodDays keeps them; raise it before they are deleted).
- Coding workflow pack (verification-first loop): write the check first, run it, show the output, change the code, run it again, fresh reviewer, diff check, handoff.
