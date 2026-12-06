---
name: tz-permissions
description: Permissions that block instead of ask: hook exit 2, deny rules for secrets, sandbox for risky runs, auto mode plus deny rules. Use when setting up a project, handling keys or .env files, or writing a blocking hook.
license: MIT
---
# tz-permissions
Own wording. Sources: handoffs/claude-code-5-handoffs-lydia-hi-2026-12-06.md, 39-claude-code-tricks-2026-12-06.md, harness-engineering-save-usage-2026-12-06.md. Rows 19-23. Settings changes only with a diff and a backup copy.
1. Never-events live in permissions, not prompt text. Deny reads of `.env`, SSH keys and licence-key files (e.g. `~/EditSutra-licence-keys`); template: the secret deny-rule template in this plugin.
2. A hook that must stop Claude exits with code 2 (stderr message is fed back). Exit 1 only shows an error and does not block (per presenter: UNVERIFIED, test with a failing hook before relying on it).
3. A Stop hook can refuse "done" until tests or format pass; keep it fast and capped so it cannot loop.
4. Auto mode (`/auto mode setup`): a second model reviews actions. UNVERIFIED: about 1 in 10 risky commands still pass, so keep deny rules on.
5. `/sandbox` or a cloud session with a code copy and no keys for long or untrusted runs. UNVERIFIED in this install: confirm the command exists first.
6. Read-only commands may be allowed (`fewer-permission-prompts`); never allow delete, push or network writes broadly.
7. Any hooks/ edit: run `claude plugin test .` and `bash tests/test_barguard.sh`.
How to test: ask Claude to read `.env`; with the deny rule it must be refused, not just warned.
Chat suggestion: "Secrets not protected: say 'add deny rules' and I will show the diff first."
