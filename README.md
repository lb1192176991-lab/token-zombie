<p align="center"><picture><source media="(prefers-color-scheme: light)" srcset="docs/img/logo-light.svg"><img src="docs/img/logo.svg" width="420" alt="TOKEN ZOMBIE"></picture></p>

<h1 align="center">Stop paying for tokens Claude Code wastes.</h1>

<p align="center">Long output gets trimmed. Your place gets saved. You get a warning before a chat grows too big.</p>

<p align="center"><b>Free for personal use</b> · Runs on your computer · No telemetry</p>

<p align="center"><a href="#install">Install</a> · <a href="docs/ALL-FEATURES.md">All features</a> · <a href="https://rishavm713-create.github.io/token-zombie/">Website</a></p>

![TOKEN ZOMBIE demo](docs/img/demo-live.svg)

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

## Why you might want it

A long chat gets expensive: each new step sends the earlier chat again. TOKEN ZOMBIE helps you keep chats lighter.

### Less noise
Long, messy output is trimmed. The full text is saved, and you can ask for it back.

### Fewer surprises
You hear about it before a chat gets too big or starts going in circles.

### Never lose your place
It saves where you stopped, so a new chat can pick up from there.

### Honest numbers
Numbers are labelled measured or estimated.

### A safety net
It blocks some destructive commands. With `tz trap`, you can plant fake secrets and get a block if an AI tool call names one. These checks help, but they can miss things.

## What we can and can't prove

| Measured in one test session | Result |
|---|---:|
| Noise kept out | **54,852 characters** |
| What TOKEN ZOMBIE itself added | 1,880 characters |
| False alarms / misses | **0 / 0** |

These are characters from one session, not a promised saving. Full end-to-end token savings are **not yet measured**. See [how we measure](docs/BENCHMARK-METHOD.md).

## Your privacy

TOKEN ZOMBIE reads your Claude Code chats on your own computer and sends no analytics to its author. By default it checks GitHub once a day for tool updates, and it asks before applying one. Some commands you run use the internet too. The [privacy notice](PRIVACY.md) lists what is stored and how to turn the daily check off.

## Remove it

```
/plugin uninstall token-zombie
```

This removes the plugin. To delete its saved data too, follow the [privacy notice](PRIVACY.md).

## Licence

There are two. **SUTRA INTELLIGENCE**, the original work here, is free for personal, non-commercial use; commercial use needs a written licence. **Open-source parts from others** keep their own licences. Versions released earlier under MIT stay MIT. Details: [LICENSE](LICENSE), [NOTICE](NOTICE), [Terms](TERMS.md).

## More

[All features](docs/ALL-FEATURES.md) · [Full guide](docs/REFERENCE.md) · [Test evidence](docs/TEST_EVIDENCE.md) · [Security](.github/SECURITY.md) · [Contribute](.github/CONTRIBUTING.md) · [About SUTRA INTELLIGENCE](SUTRA-INTELLIGENCE.md)

---

A [SUTRA INTELLIGENCE](https://github.com/rishavm713-create/sutra-intelligence-site) product · Created by [Rishav Mishra](https://github.com/rishavm713-create) · [Portfolio](https://rishavm713-create.github.io/) · [EditSutra](https://editsutra.github.io/)
