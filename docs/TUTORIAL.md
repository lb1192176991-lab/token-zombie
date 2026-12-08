# How to cut Claude Code token waste

A 10-minute walk-through of TOKEN ZOMBIE (TZ), a free local plugin for Claude Code. Every claim here is also in the [README](../README.md); nothing below needs a paid service.

## 1. Why tokens get wasted

Every message re-sends the whole chat to Claude. A long test log, a big file read or a noisy build output is paid for again on every step after it, and it pushes the chat towards its plan limit. TZ trims that output as it happens, keeps every error line, and saves the full text on your computer.

## 2. Install

You need Claude Code and Python 3.8+. Paste into the Claude Code chat box:

```text
/plugin marketplace add rishavm713-create/token-zombie
/plugin install token-zombie@token-zombie
```

Or from a terminal:

```bash
claude plugin marketplace add rishavm713-create/token-zombie && claude plugin install token-zombie@token-zombie
```

Check it works:

```text
/token-zombie:tz status
```

It shows chat size and usage; anything it cannot measure is marked unknown.

## 3. What trimming looks like

You do not run anything. When a tool prints a lot (a test log, a large file), Claude sees a short version that keeps every error line, plus a note like this (example output; the id differs):

```text
[TOKEN ZOMBIE trimmed: 100 middle lines (15423 chars) not shown. Full text: tz recall c0775256e9 --grep PATTERN  (or --lines A-B)]
```

The full text is saved locally. Nothing is sent to the author, and no model call is made to do the trimming. TZ also blocks risky commands and secret-file reads before they run, warns when the chat is getting big or the cache is going cold, and saves a continuation note before Claude compacts a chat.

## 4. Get the full text back: `tz recall`

Claude runs this itself when it needs the detail. You can run it too, using the id from the note:

```bash
tz recall c0775256e9 --grep ERROR
tz recall c0775256e9 --lines 1-200
tz recall --search "login timeout"
```

`--grep` returns only matching lines, `--lines` a range, and `--search` looks across saved text (add `--handoffs` or `--memory` to search those).

## 5. See your own number: `tz gain`

```bash
tz gain
```

It prints tokens saved minus TZ's own overhead, and labels each line as measured or estimated. Savings are counted only for events TZ recorded. End-to-end savings (the same task with and without TZ) are not measured yet, so TZ claims no total percentage; see [Measured, not promised](../README.md#measured-not-promised).

## 6. Handoff notes between chats

Long chats cost more on every step, so it pays to start a fresh chat per task. TZ saves a note for the next chat when one ends unfinished, and you can write one yourself at any time:

```bash
tz handoff --task "Add login" --done "form built" --left "validation" --next "add email check"
```

```text
Status: tests not run
Done (UNVERIFIED): form built
Left: validation
NEXT ACTION: add email check
```

A new chat in the same folder picks the note up.

## 7. Remove it

```text
/plugin uninstall token-zombie
```

What else the uninstall removes (for example the local store of saved text, or handoff notes in your project) is not verified yet; it is an open item in the [roadmap](ROADMAP.md).

## Other agents

Claude Code is the tested target. Codex, Cursor, Gemini and others get a rules file only and are experimental: see [Compatibility](COMPAT.md).

## More

[All features](ALL-FEATURES.md) · [Full guide](REFERENCE.md) · [Roadmap](ROADMAP.md)
