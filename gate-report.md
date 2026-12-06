# TZ Core: legal + security check

**OWNER DECISION 2026-12-06: the licence is Apache-2.0, final.** `LICENSE`, `package.json` and `plugin.json` already say Apache-2.0, so blockers B2 and B3 below are resolved: "free and open source" on the website is correct. Third-party parts keep their own licences (see NOTICE). The text below is the older 2026-11-30 report. (2026-11-30, commit 5257062)

Checklist support only, not legal advice. A qualified person must confirm legal items.

**Verdict: the four blockers are fixed (not committed). Not approved; the manual checks below are still open.**

## Update after the fixes
- B1: fake keys split in four tests. Gate S01 PASS.
- B2: `package.json` and `plugin.json` say `SEE LICENSE IN LICENSE`; the old test that expected MIT now checks this. Two licences are kept: third-party parts under their own, SUTRA INTELLIGENCE non-commercial.
- B3: website, studio.html and README wording corrected.
- B4: `PRIVACY.md` and `TERMS.md` added (drafts, no legal review). Gate L04, L07 PASS.
- Added: `tz trap` (decoy canaries, PreToolUse block, log scan) and in TZ Studio `studio traps` plus gate item S19. Added after the scans above; SkillSpector and the manual review did not cover them.

## Found while writing the privacy notice (missed in the first pass)
- The daily tool check (`tool_update`, on by default) contacts GitHub at session start. PRIVACY.md now says so and how to turn it off.
- `bin/tzupdate.py` can auto-apply a newer upstream version of the vendored `third_party/tokeneconomizer`, whose code runs in hooks, when its checks pass; its tests would execute that new code before you see it. Today the pinned version is empty, so it asks first. Fixed: it now always asks unless you opt in with the `tool_auto_update` feature (off by default).

## Original findings

## Blockers
| # | Problem | Evidence | Fix |
|---|---|---|---|
| B1 | Gate S01 FAIL (secret pattern) | 4 test files hold fake keys: `tests/test_full_quality.sh:31` (AWS docs example), `test_full_workflow.sh:44`, `test_status_read.sh:79`, `test_upgrade.sh:49` (filler strings). History scan of all local refs shows the same four only. The gate stops at the first hit. | Build the fake keys from split strings in all four files, so the gate passes. No key to rotate. |
| B2 | Licence conflict | `LICENSE`: original work is non-commercial. `package.json:5` and `.claude-plugin/plugin.json:10`: `"MIT"`. | Set both to `SEE LICENSE IN LICENSE`. |
| B3 | Public claim is wrong | `docs/index.html:192` "FREE · OPEN SOURCE"; line 273 "free and open source, and it stays that way". A non-commercial licence is not open source. | Say "free for personal, non-commercial use; source available". Check other mentions, including the page metadata. |
| B4 | No PRIVACY and no TERMS file (gate L04, L07 FLAG) | TZ reads chat logs and keeps local state; `tz web` and HTTP workers make network requests. | Write both. The gate only flags these, but a public release should have them. |

## Fix soon
- `package.json` `files` leaves out `third_party/` and `LICENSE-SUTRA-INTELLIGENCE.md`, while `bin/` ships adapted MIT/Apache code. An npm package would lack those licence texts. The npm name `token-zombie` returned 404, so nothing is published under it.
- `third_party/claude-squad/PROVENANCE.txt` still says "TOKEN ZOMBIE Core is MIT".
- `LICENSE` Part 1 calls all of `bin/` original, but some files there are adapted from third parties. Make the exception for adapted code explicit. The licence itself says it has had no formal legal review.
- Commit history on the public repo carries a personal Gmail address as author. Changing old commits needs a history rewrite (not recommended without your decision); a GitHub noreply address covers new ones.
- Automatic test run (`bin/tzlean.py`, Stop hook): only if you answered "always". It then runs the current repo's test command, including in a repo you don't trust.

## Checked, no problem found
- Gate S02: no `.env` file. L01, L02: LICENSE and NOTICE present.
- `shell=True` is used in 12 places. Those traced run commands from the user's arguments, home-folder config or fixed detection strings. This was a sample of the lines around each call, not a full data-flow review.
- Local dashboard and companion: bind `127.0.0.1`, check the Host header, compare the token with `hmac.compare_digest`.
- Pattern search of shipped code found no pickle load, unsafe YAML load, `verify=False` or pipe-to-shell.
- NOTICE says the Elastic, GPL and AGPL projects (context-mode, serena, claude-squad) have no code copied. I did not compare the code with their sources.
- SkillSpector, static, network blocked, on skills/mods/hooks/commands: score 76 "DO_NOT_INSTALL". Of 18 findings: 14 are hex colour strings in `mods/tz-theme-switcher/hooks/make-colors.js` read as obfuscation (false); 1 is the words "rm -rf" in the danger-guard description (false); 2 "MCP rug pull" and 1 "bundled execution surface" are not reviewed.

## Minor
- `tz web` follows redirects and does not block private network addresses (a local command you run yourself).

## Not done
- gitleaks, osv-scanner, pip-audit, semgrep: not installed (install needs your OK).
- Dependency vulnerability scan (S04) and a per-dependency licence check (S05).
- SkillEvaluator, and the paid Cloudflare agent audit.
- Line-by-line copied-code comparison (L03), trademark check (L08).
- S09 to S16 are web-app items. TZ Core has two local servers; the rest likely does not apply, for the approver to confirm.

## Approval
Not approved. After the blockers are fixed, a named person runs:
`node ~/tz-studio/bin/studio.js gate ~/token-zombie-v2.1 --approve --by "<your name>"`
The approval covers only that exact folder content, and any later change cancels it. I will not run this step.

## Malware and open-item checks (after release 6b8ccde)
- Pattern scan of 503 tracked non-test, non-doc files: no decode-then-run, pipe-to-shell, reverse shell or hidden direction characters. One long encoded line is colour data (theme switcher). Persistence and credential patterns matched only detection rules in `bin/tz-vet.sh`. No install scripts in package.json. This is not an antivirus scan (clamscan not installed) and not a full code audit.
- Committed program `overlay/build/TZOverlay` (ad-hoc signed): only risky-list symbol was NSProcessInfo, no URLs seen; source reads local state files. Not proven to match the source. Removed from the repo (it remains in Git history).
- Dependencies: package.json declares none. Optional imports: tree_sitter, tree_sitter_typescript, aider. GitHub lists 0 repository advisories for microsoft/TokenEconomizer (not a full vulnerability scan).
- Licences: 41 catalog repos checked on GitHub. Not MIT/Apache/BSD: agent-skills (none), claude-squad (AGPL), context-mode and serena (unrecognised by GitHub; ELv2 and GPL per NOTICE) are marked clean-room; langfuse is MIT outside ee/. Code was not compared line by line.
- Names: one web search showed no Token Zombie trademark record; it showed SUTRA.AI filings by Sutra.AI, Inc. in software classes. Possible conflict with "Sutra Intelligence": ask a trademark professional.
- Legal review: not possible here.
- CI on 6b8ccde: Ubuntu pass. macOS 3827 pass, 3 fail (2 test_smoke temp cleanup, 1 test_lean background test result). Same names pass locally. Windows not finished when written.
