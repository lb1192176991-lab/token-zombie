<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/img/logo-light.svg"><img src="docs/img/logo.svg" width="420" alt="TOKEN ZOMBIE"></picture></p>

<h1 align="center">Stop paying for tokens Claude Code wastes.</h1>

<p align="center"><b>One plugin. Two lines to install.</b><br>Noisy output gets cut. The full text is kept. Your place gets saved.</p>

<p align="center"><b>Open source (Apache 2.0)</b> · Runs on your computer · No telemetry</p>

<p align="center"><a href="#install"><b>Install it now →</b></a> · <a href="docs/ALL-FEATURES.md">All features</a> · <a href="https://rishavm713-create.github.io/token-zombie/">Website</a></p>

> **New in v2.3.0:** one command, `tz do`, for most jobs; optional free helper tools (all off until you turn them on); a checklist that proves what is built; and a zombie that scratches when you click the title. [See what's new](#new-in-v230-in-plain-words) · [Release notes](https://github.com/rishavm713-create/token-zombie/releases/tag/v2.3.0)

<p align="center"><img src="docs/media/tz-launch.gif" width="820" alt="TOKEN ZOMBIE demo: a 1,201-line test log is trimmed, the failing line stays, and the full text can be recalled"></p>

## What you get, in plain words

**First, what is a "token"?** Claude reads and writes in small pieces of text called tokens. The more it has to read, the faster you use up your plan or your money. A long chat gets read again at every new step.

TOKEN ZOMBIE is a free add-on for Claude Code. It helps Claude read less of what it doesn't need. You don't need to know how to code to understand what it does:

| Has this happened to you? | How TOKEN ZOMBIE helps |
|---|---|
| Pages of confusing text fill your chat | **It keeps a short version** in the chat and saves the full text, so you can ask for it |
| Your chat gets very long and uses up your limit | **It helps keep the chat smaller** |
| You don't notice the chat is too long until it's a problem | **It warns you early** |
| You start a new chat and have to explain everything again | **It saves where you stopped**, so the new chat can continue |
| You worry Claude might delete something important | **It blocks some risky actions.** It can't catch everything, so still keep backups |

You use Claude Code the same way as before. How much you save depends on your work, and we don't promise a smaller bill.

## One test run. 1,201 lines.

In our sample test log, TOKEN ZOMBIE cut about **9,973 tokens to about 121**. The failing line stayed in view. One command brings the rest back.

<sub>One made-up sample log. Tokens are estimates. Your results will differ.</sub>

## The offer

| | What you get |
|---|---|
| **The result** | Less noise in your chat, so there is less to send again at every step |
| **The proof** | The sample above, [what we measured](#what-we-can-and-cant-prove), and [how we measure](docs/BENCHMARK-METHOD.md) |
| **How fast** | Two lines to install. [Try it in your first session](#try-it-in-your-first-session) |
| **How much work** | Keep using Claude Code as you do now |
| **Your risk** | Free and open source. [One line removes the plugin](#remove-it) |

**Also in the box:** a warning before a chat grows too big · a saved note so a new chat can pick up your task · a map and search for your code and notes · checks that block some destructive commands.

**One developer’s estimates:** about 13.9M tokens saved in 1 day (best day) and about 41.9M in 7 days, from starting fresh chats. These are not measured savings or money off a bill, and your results will differ.

## New in v2.3.0, in plain words

You don't need to be a coder. Everything below is optional, free and runs on your computer.

| What's new | What it means for you |
|---|---|
| **`tz do`**, one command | Instead of remembering many commands, type `tz do` and a word: `map` (see your project), `find` (search it), `read` (open a file short), `convert` (PDF or Word to text), `cache` (is Claude's memory still warm?), `cost`, `check`. It picks the right tool for you. |
| **Optional helper tools** (`tz oss status`) | 14 free open-source tools sit behind that command. **All are off** until you type `tz oss on NAME`, so nothing changes by itself. Only one text shortener can be on at a time. |
| **`tz do remember`** | Saves a short list of what you asked and what changed in a chat, so you can search it later. No background program, no extra Claude cost, nothing sent anywhere. |
| **A checklist you can trust** (`tz ledger`) | Lists every item we planned (202) and shows from the real files whether it is built. It can't say "done" without proof. |
| **Cache timer** (`tz cache`) | Claude remembers a chat for a short time. This tells you when that memory goes cold, because the next message then costs more. |
| **Protect secrets** (`tz settings --deny`) | Adds rules so Claude can't read your password files (`.env`, SSH keys). Makes a backup first and only adds what is missing. |
| **New skills** | Seven short guides Claude can use when needed, for example "prove it works before saying done". |
| **The zombie scratches** | Click the TOKEN ZOMBIE title, or type `/scratch`. |

**What we haven't measured:** the new helper tools have not been tested for how many tokens they save, so we make no savings claim for them. The full test suite passes (3,957 checks).

## Install

Paste these two lines into the Claude Code chat box.

```
/plugin marketplace add rishavm713-create/token-zombie
/plugin install token-zombie@token-zombie
```

Prefer a terminal?

```
claude plugin marketplace add rishavm713-create/token-zombie
claude plugin install token-zombie@token-zombie
```

That's it. Keep using Claude Code as you did before. You need Claude Code and Python 3. Windows support is in beta.

## Try it in your first session

In Claude Code, type:

```
/token-zombie:tz status
```

It shows how big your chat is. Values it can't measure are marked as unknown.

Three more things you can try from a copy of this repo. The output below is from real runs.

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

## What we can and can't prove

| One test session | Tokens (estimate) | Measured characters |
|---|---:|---:|
| Noise kept out of the chat | **about 13,700** | 54,852 |
| What TOKEN ZOMBIE itself added | about 470 | 1,880 |
| Kept out, after its own cost | **about 13,200** | 52,972 |

False alarms / misses in that session: 0 / 0. Tokens are estimated as characters ÷ 4. This is one session, not a promised saving. Full end-to-end token savings are **not yet measured**. See [how we measure](docs/BENCHMARK-METHOD.md).

## Your privacy

TOKEN ZOMBIE reads your Claude Code chats on your own computer and sends no analytics to its author. The daily check of GitHub for tool updates is off unless you turn it on. Some commands you run use the internet too. The [privacy notice](docs/legal/PRIVACY.md) lists what is stored and how to turn the daily check off.

## One more thing

Install it, work as usual for one session, then [tell us what broke or what helped](https://github.com/rishavm713-create/token-zombie/discussions). If it earns a place in your setup, a star helps other people find it.

```
claude plugin marketplace add rishavm713-create/token-zombie
claude plugin install token-zombie@token-zombie
```

## Remove it

```
/plugin uninstall token-zombie
```

This removes the plugin. To delete its saved data too, follow the [privacy notice](docs/legal/PRIVACY.md).

## Licence

TOKEN ZOMBIE is open source under the **Apache License 2.0**. The design and glue that make its parts work together are **SUTRA INTELLIGENCE**; keep the [NOTICE](NOTICE) credits when you share it. **Open-source parts from others** keep their own licences. Versions released earlier under MIT stay MIT. Details: [LICENSE](LICENSE), [NOTICE](NOTICE), [Terms](docs/legal/TERMS.md).

## More

[All features](docs/ALL-FEATURES.md) · [Full guide](docs/REFERENCE.md) · [Test evidence](docs/TEST_EVIDENCE.md) · [Security](.github/SECURITY.md) · [Contribute](.github/CONTRIBUTING.md) · [About SUTRA INTELLIGENCE](docs/legal/SUTRA-INTELLIGENCE.md)

---

A [SUTRA INTELLIGENCE](https://github.com/rishavm713-create/sutra-intelligence-site) product · Created by [Rishav Mishra](https://github.com/rishavm713-create) · [Portfolio](https://rishavm713-create.github.io/) · [EditSutra](https://editsutra.github.io/)

**New (unreleased):** cache timer and once-per-event nudge, report-only update radar, 7 short skills for cache habits, proving work, agent design, permissions, lean rules files, tool testing and workflow packs. See CHANGELOG.md and docs/TZ-SCRIPTS.md.
