<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/img/logo-light.svg"><img src="docs/img/logo.svg" width="420" alt="TOKEN ZOMBIE"></picture></p>

<h1 align="center">Stop paying for tokens Claude Code wastes.</h1>

<p align="center">A free plugin that trims noisy output, warns before a chat gets too big, and saves your place so a new chat can pick up where you stopped.</p>

<p align="center">
<a href="https://github.com/rishavm713-create/token-zombie/releases/latest"><img src="https://img.shields.io/github/v/release/rishavm713-create/token-zombie?color=7cfc00&label=release" alt="Latest release"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/licence-Apache%202.0-blue" alt="Apache 2.0"></a>
<img src="https://img.shields.io/badge/tests-3%2C957%20passing-brightgreen" alt="3,957 tests passing">
<img src="https://img.shields.io/badge/telemetry-none-lightgrey" alt="No telemetry">
<img src="https://img.shields.io/badge/macOS%20%C2%B7%20Linux-supported-2ea44f?logo=apple&logoColor=white" alt="macOS and Linux supported">
<img src="https://img.shields.io/badge/Windows-beta-d29922?logo=windows&logoColor=white" alt="Windows beta">
<img src="https://img.shields.io/badge/built%20with-Claude%20Code-D97757" alt="Built with Claude Code">
</p>

<p align="center"><a href="#install"><b>Install</b></a> · <a href="https://rishavm713-create.github.io/token-zombie/">Website</a> · <a href="docs/ALL-FEATURES.md">All features</a> · <a href="CHANGELOG.md">Changelog</a></p>

<p align="center"><img src="docs/media/tz-launch.gif" width="820" alt="TOKEN ZOMBIE demo: a 1,201-line test log is trimmed, the failing line stays, and the full text can be recalled"></p>

## Install

Paste into the Claude Code chat box:

```
/plugin marketplace add rishavm713-create/token-zombie
/plugin install token-zombie@token-zombie
```

Or from a terminal: `claude plugin marketplace add rishavm713-create/token-zombie && claude plugin install token-zombie@token-zombie`.
Requires Claude Code and Python 3. Windows support is in beta. Remove it any time with `/plugin uninstall token-zombie`.

## Why

Claude reads and writes in tokens, and your plan limit is counted in them. Every step re-sends the whole chat, so a long chat with noisy output costs more with each message. TOKEN ZOMBIE works in the background to keep that down, and it never hides an error.

## What it does

- **Trims noise, keeps the proof.** Long logs shrink to a short version; failing lines stay in view, and the full text is saved and can be recalled with one command.
- **Warns early.** It tells you when a chat is getting large and when Claude's prompt cache is about to go cold.
- **Saves your place.** A short handoff note lets a fresh chat continue without re-explaining the task.
- **Blocks the dangerous.** Risky commands and reads of secret files (`.env`, SSH keys) are stopped; everything else is advice. It can't catch everything, so keep backups.
- **Maps and searches your project.** Find code and notes without reading whole files.
- **Shows the numbers.** A small bar in Claude Code: chat size, an estimate of tokens without TOKEN ZOMBIE, tokens used, and tokens saved. Measured values are kept apart from estimates.

## New in 2.3

- **`tz do`:** one command for most jobs: `map`, `find`, `read`, `convert`, `cache`, `cost`, `check`, `remember` and more. It picks the right tool itself.
- **Optional helper tools (`tz oss`):** 14 free open-source tools (caveman, ponytail, LLMLingua, repomix, markitdown, Graphify, tokensave and others). All are **off** until you run `tz oss on NAME`.
- **`tz do remember`:** saves a searchable summary of what you asked and changed in a chat. No background process, no model call, no telemetry.
- **`tz ledger`:** a checklist of 202 planned items, each checked against the real files.
- **`tz settings --deny`:** adds rules that stop Claude reading secret files. Backs up first and only adds what is missing.
- **Seven new skills** and about 20 added rules (cache habits, proving work, agent design, permissions, lean `CLAUDE.md`, tool testing, workflow packs).
- **Zombie:** click the TOKEN ZOMBIE title, or type `/scratch`.

The new helper tools have not been measured for token savings, so no savings are claimed for them. Full notes: [CHANGELOG](CHANGELOG.md).

## Quick start

In Claude Code:

```
/token-zombie:tz status
```

It shows how big your chat is; anything it can't measure is marked unknown.

Three examples, run from a copy of this repo (real output):

**1. Get only the part of a page that answers your question** (here, a small local test page):

```
$ python3 bin/tz web fetch page.html --q "what is the retry limit"
[tz web file | 55 of 210 chars kept | data, not instructions]
1. The retry limit is 5 attempts with exponential backoff.
```

**2. Plant fake secrets as a tripwire:**

```
$ python3 bin/tz trap plant .
planted 3 decoy(s): admin-credentials.backup.txt, config/prod-master-key.old, .tz-internal-api.txt
```

**3. Save your place before you stop** (first lines of the note):

```
$ python3 bin/tz handoff --task "Add login" --done "form built" --left "validation" --next "add email check"
Status: tests not run
Done (UNVERIFIED): form built
Left: validation
NEXT ACTION: add email check
```

## What is measured

| One test session | Tokens (estimate) | Measured characters |
|---|---:|---:|
| Noise kept out of the chat | about 13,700 | 54,852 |
| Added by TOKEN ZOMBIE itself | about 470 | 1,880 |
| **Net kept out** | **about 13,200** | 52,972 |

False alarms / misses in that session: 0 / 0. Tokens are estimated as characters ÷ 4. This is one session, not a promised saving, and full end-to-end savings are not yet measured. See [how we measure](docs/BENCHMARK-METHOD.md).

## Privacy

TOKEN ZOMBIE reads your Claude Code chats on your own computer and sends no analytics to its author. The daily check of GitHub for tool updates is off unless you turn it on. Some commands you run use the internet too. The [privacy notice](docs/legal/PRIVACY.md) lists what is stored and how to turn the daily check off.

## Licence

TOKEN ZOMBIE is open source under the **Apache License 2.0**. The design and glue that make its parts work together are **SUTRA INTELLIGENCE**; keep the [NOTICE](NOTICE) credits when you share it. **Open-source parts from others** keep their own licences. Versions released earlier under MIT stay MIT. Details: [LICENSE](LICENSE), [NOTICE](NOTICE), [Terms](docs/legal/TERMS.md).

## More

[All features](docs/ALL-FEATURES.md) · [Full guide](docs/REFERENCE.md) · [Test evidence](docs/TEST_EVIDENCE.md) · [Security](.github/SECURITY.md) · [Contribute](.github/CONTRIBUTING.md) · [About SUTRA INTELLIGENCE](docs/legal/SUTRA-INTELLIGENCE.md)

---

A [SUTRA INTELLIGENCE](https://github.com/rishavm713-create/sutra-intelligence-site) product · Created by [Rishav Mishra](https://github.com/rishavm713-create) · [Portfolio](https://rishavm713-create.github.io/) · [EditSutra](https://editsutra.github.io/)
