# Spec: serena-style symbol tools (clean-room)
Source of behaviour: public README/docs idea only. Licence unclear, no code read.
Goal: work on code by symbol instead of reading whole files.
Behaviour:
1. outline: list symbols (functions, classes) in a file with line numbers.
2. find: locate a symbol by name across the repo.
3. body: return only that symbol's source lines.
4. replace: swap only that symbol's lines for new text, leave the rest untouched.
Non-goals: no language server, no network, no model call, no daemon.
Our implementation: bin/tzoss_symbols.py (stdlib only).
Check: replace on one function leaves every other line byte-identical.
