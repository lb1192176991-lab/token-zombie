# Ledger how-to
- `python3 bin/tzledger.py` prints every item with status; exit 1 if any item has no/partial evidence. `--md` writes docs/ledger/MASTER-LEDGER.md; `--only STATUS`; `--json`.
- Status: NOT STARTED / PARTIAL (some checks fail) / BUILT (files exist, uncommitted or changed) / MERGED (built + committed + clean) / OWNER-ONLY.
- WIRED column: Y all wired-checks pass, N some fail, - item has no wired check (cannot be proven wired, so listed under "Not WIRED").
- Edit catalog/ledger.json only to add items/checks (types: file, grep, count, pysyntax, absent, cmd). Never report "done" without running this.
