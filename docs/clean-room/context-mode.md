# Spec: context-mode (clean-room)
Source of behaviour: public README/docs idea only. Licence unclear, no code read.
Goal: large command or tool output must not flood the chat.
Behaviour:
1. If output is bigger than a size limit, store it in a local file/index.
2. Return to the chat only a short summary plus an id and size.
3. Later, search the stored output by keyword or line range and return only matches.
4. Stored items expire or can be listed and cleared.
Non-goals: no model calls, no network, no daemon.
Our implementation: bin/tzoss_contextmode.py (stdlib only).
Check: a 1 MB output yields a short stub; search returns the right lines.
