# hookify and ralph-loop check (2026-11-30)
Source: public READMEs of anthropics/claude-plugins-official, plugins/hookify and plugins/ralph-loop (SEEN, fetched 2026-11-30). Both LICENSE files are Apache-2.0 (SEEN). The older anthropics/claude-code repo is "all rights reserved", so nothing from it is used. Our code is independent (clean-room from the README); NOTICE entry added.

## hookify (markdown rules -> warn/block hooks)
| Feature | TZ already has | Action |
|---|---|---|
| Block dangerous bash (rm -rf etc.) | `tz safe`, tzshell/tzrules destructive catalogue + custom rulebook (cc-safety-net idea) | have |
| Advice rules on reads/bash/context | `tz policy` (advice-only) | have |
| Rules as plain markdown files, per project | no | ADDED `tz hookify` (same frontmatter fields, so files stay portable) |
| Events bash / file / prompt / stop / all | partly (policy) | ADDED in matcher; wiring = HOOK-SNIPPETS.md #2 |
| Conditions with operators (regex_match, contains, equals, not_contains, starts_with, ends_with), all must match | no | ADDED |
| warn vs block | policy is advice only | ADDED (block needs the hook snippet) |
| enable/disable, list, test a rule | no | ADDED `on`/`off`/`list`/`test` |
| Create a rule from conversation analysis (/hookify with no args) | no | SKIPPED: needs an LLM pass; Claude can write the file with `tz hookify new` on request |
| Interactive configure UI | no | SKIPPED: `on`/`off` cover it |
Status: PARTIAL until the hook snippet is applied by the hook owner.

## ralph-loop (Stop hook keeps feeding the same prompt)
| Feature | TZ already has | Action |
|---|---|---|
| Loop discipline rules (score, keep if better, log rounds) | skill tz-loop (asks owner first) | have |
| Iteration cap / stuck detection | tzteam max_iterations, tzstuck, loop guard (build session) | have |
| Repeat the same prompt until done, Stop hook | no | ADDED state + `decide()` in `tz ralph`; wiring = HOOK-SNIPPETS.md #3 |
| --max-iterations safety | n/a | ADDED, required, default 10 |
| --completion-promise `<promise>TEXT</promise>` exact match | n/a | ADDED |
| status / cancel | n/a | ADDED |
| Windows bash workaround | n/a | SKIPPED: ours is Python, no bash hook |
Status: PARTIAL until the Stop snippet is applied. Never self-starts (owner rule: ask first). Not measured; loops cost tokens, use only with a real test as the score.
