---
name: tz-clean-code
description: Opt-in clean-code bias for everyday implementation: naming, small functions, clear mutation and error boundaries. Use only when the owner turns it on with `tz setup rules on`.
license: MIT
attribution: Rules condensed from ciembor/agent-rules-books (MIT), clean-code nano/mini files, inspired by Robert C. Martin's Clean Code. See NOTICE.
---

# Clean code (short)

Working code is not automatically clean code.

- Preserve behavior. Write for the next reader. Leave touched code cleaner, in scope only.
- Use precise names. One term per concept.
- Split a function that both mutates and answers. Split boolean flags out of functions.
- Keep one level of abstraction per function. Keep parameters few and meaningful.
- Keep the happy path readable. Make errors and cleanup explicit. Never hide them.
- Comments give rationale or contracts only. If a comment explains the flow, simplify the code.
- Reduce shared mutable state before adding branches.
- Remove the one smell most likely to make the next change risky.

Final check: behavior kept? names clear? mutation boundaries clear? one smell removed?
