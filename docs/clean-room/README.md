# Clean-room rules
HARD RULE A: if a project is not open source, or its licence is unclear or
non-commercial, we do clean-room work: write a spec first in our own words,
from public docs/README behaviour only, then write our own code from the spec.
Never read or copy its source. Record the licence status in third_party/<name>/.
Open-source (MIT/Apache/BSD) code may be reused only with LICENSE and NOTICE kept.

Specs:
- context-mode.md - keep big tool output out of chat (bin/tzoss_contextmode.py)
- serena.md - symbol-level outline/find/body/replace (bin/tzoss_symbols.py)
- cursor-plugins.md - deslop and create-verification ideas
