#!/usr/bin/env python3
"""TZ hook-text slimmer: every TOKEN ZOMBIE notice a hook injects into the model context passes through slim().

Measured (tz hooktext, 14 days, 2026-12-08): TZ's own injected text cost about as much as its trims saved.
Rules, per session (and per subagent):
- a notice is sent again only when its state changes: the same text (numbers ignored) is said once;
  chat-size notices once per 50k step; context-growth notices once per 50k step;
- long standing-order texts are shortened (REWRITE); auto_split says its full order once, then a short form;
- several one-line notices are merged into one line;
- only the chatty notices in DEDUPE are deduped; blocks, per-call advice and notices with a body always pass.
State resets at SessionStart (compaction or a new chat drops what was said). Off: TZ_FEAT_HOOK_SLIM=0.
Fail-open: any error returns the text unchanged.
"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, re

ROOT = os.path.expanduser('~/.claude/token-zombie')
MARK = 'TOKEN ZOMBIE'
STEP = 50  # k tokens between repeated size notices

# Only these chatty, repeating notices are deduped; anything else (blocks, per-call advice, loops, stuck, traps,
# continuation, start context, multi-line notices with a body) always passes.
DEDUPE = re.compile(r'^TOKEN ZOMBIE:? ?(chat \d|chat is \d|task: \+|stay-or-fresh|auto_split|policy \(advice|task switch|product:|'
                    r'coding task|may need|skill packs on|choice \[|always start fresh|churn|diff check|no skill pack|handoff notes oversized|'
                    r'archive:|started in ~|plan: big|hint: bulk|model: mechanical|minimal:|defaults:|\(suggestion\))')

# Old long wordings -> minimum words. Group refs keep the dynamic parts.
REWRITE = [
    (re.compile(r'TOKEN ZOMBIE: chat is (\d+)k tokens past start\. Never stop the running task for size.*?\(write the handoff first\)\.', re.S),
     r'TOKEN ZOMBIE: chat \1k tokens. Keep going until the task is done; no big reads or images.'),
    (re.compile(r'TOKEN ZOMBIE: chat is (\d+)k tokens past start\. If this prompt continues the unfinished task.*?(?=\n|$)', re.S),
     r'TOKEN ZOMBIE: chat \1k tokens. Same task: keep going. NEW task: handoff first, then a fresh session.'),
    (re.compile(r'TOKEN ZOMBIE: chat is (\d+)k tokens past start; every step re-sends all of it\..*?and continue"\)\.', re.S),
     r'TOKEN ZOMBIE: chat \1k tokens (hard). Do not drop the task. At the next safe point write the handoff (<=30 lines), '
     r'then move the rest to a fresh session (hand_off_to_session; else tell the owner: new chat, read <handoff> and continue).'),
    (re.compile(r'TOKEN ZOMBIE task switch: this looks unrelated to the earlier work\..*?(?=\n|$)', re.S),
     'TOKEN ZOMBIE task switch: unrelated to earlier work. Finish the running task first, then offer a fresh start (handoff first).'),
    (re.compile(r'TOKEN ZOMBIE policy \(advice, not a block\) \['), 'TOKEN ZOMBIE policy (advice) ['),
    (re.compile(r'TOKEN ZOMBIE \(suggestion\): coding task: follow tz code \(.*?\)\.'),
     'TOKEN ZOMBIE: coding task: tz code (plan, build all, test once, review diff, ship after owner OK).'),
    (re.compile(r'TOKEN ZOMBIE \(suggestion\): this task may need (.*?) \(off now\)\. If so: (tz ondemand on [^;]*?) ; it is turned off again when this chat ends\.'),
     r'TOKEN ZOMBIE: may need \1 (off): \2 (off again at chat end).'),
    (re.compile(r'TOKEN ZOMBIE this task: ~(\d+)k tokens of context growth \(tz tasks\)'), r'TOKEN ZOMBIE task: +\1k context'),
    (re.compile(r'TOKEN ZOMBIE: skill pack\(s\) turned on for this task: (.*?) \(use their skills now; tz brief done turns them off\)\.'),
     r'TOKEN ZOMBIE: skill packs on: \1 (use their skills; tz brief done turns them off).'),
    (re.compile(r'TOKEN ZOMBIE stay-or-fresh \[est\]: if this prompt is a NEW task, a fresh session is cheaper \((.*?)\)\. New task:.*?stay here\.', re.S),
     r'TOKEN ZOMBIE stay-or-fresh [est]: a NEW task is cheaper fresh (\1): tz handoff + tz state, then start_session (brief: handoff + STATE.md only). Same task: stay here.'),
    (re.compile(r'TOKEN ZOMBIE: no installed skill pack matches this task\..*?Otherwise skip and do the task\.', re.S),
     'TOKEN ZOMBIE: no skill pack matches. If no installed skill covers it: find-skills (`npx skills find <q>`); '
     'install only >=1K installs from a known owner, say what you installed. Else just do the task.'),
]



def _lean():
    """Current core-rules text (tz-start.py LEAN), read without running tz-start."""
    import ast
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tz-start.py'), encoding='utf-8').read()
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'LEAN':
            return ast.literal_eval(n.value)
    return ''


# older core-rules versions (recorded transcripts, stale installs) -> the current short text
REWRITE.append((re.compile(r'TOKEN ZOMBIE core rules \(lean rules\)\. Replies: answer first, terse; no greeting, recap, filler or offers\..*?'
                           r'what you skipped or did not check\.', re.S), lambda m: _lean() or m.group(0)))

# auto_split: full order once per session, then this short form (the plan part is always kept).
SPLIT_RE = re.compile(r'TOKEN ZOMBIE \(owner standing order, auto_split\): (\d+) independent tasks in this prompt\..*?\(max (\d+) at once.*?(Plan: .*)', re.S)
SPLIT_FULL = (r'TOKEN ZOMBIE auto_split (owner order): \1 independent tasks. Start them now in parallel, no card: start_session user_asked, '
              r'one per task (max \2, rest as cards), cheapest model, own worktree/branch; parallel subagents inside; build all, test once, '
              r'commit on the branch. Then merge here, run the full tests once, push only after owner OK. \3')
SPLIT_SHORT = r'TOKEN ZOMBIE auto_split: \1 independent tasks: parallel sessions per the owner order above. \3'

SIZE_RE = re.compile(r'^TOKEN ZOMBIE:? chat (?:is )?(\d+)k tokens(?: past start[.;]|\.| \(hard\))')  # tier lines with a handoff path are not size-deduped
GROW_RE = re.compile(r'^TOKEN ZOMBIE task: \+(\d+)k context')
STAY_RE = re.compile(r'^TOKEN ZOMBIE stay-or-fresh .*?history (\d+)k')


def on():
    try:
        import tzlib
        return tzlib.feature('hook_slim')
    except Exception:
        return os.environ.get('TZ_FEAT_HOOK_SLIM', '1').strip() not in ('0', 'off', 'false', '')


def notices(text):
    """(prefix, [notice, ...]): split at each TOKEN ZOMBIE that starts a line or follows a sentence end.
    A notice keeps its body lines (start context, continuation) up to the next notice."""
    cuts = [m.start() for m in re.finditer(MARK, text)
            if m.start() == 0 or text[m.start() - 1] == '\n' or (text[m.start() - 1] == ' ' and m.start() > 1 and text[m.start() - 2] in '.!?)]')]
    if not cuts:
        return text, []
    return text[:cuts[0]], [text[a:b].strip() for a, b in zip(cuts, cuts[1:] + [len(text)])]


def _key(n):
    """(key, state): the notice is sent when state differs from the last one sent under key."""
    m = SIZE_RE.match(n)
    if m:
        return 'size', int(m.group(1)) // STEP
    m = GROW_RE.match(n)
    if m:
        return 'grow', int(m.group(1)) // STEP
    m = STAY_RE.match(n)
    if m:
        return 'stay', int(m.group(1)) // STEP
    return 'txt:' + re.sub(r'\s+', ' ', re.sub(r'\d+', '#', n))[:300], 1


def slim(event, text, st):
    """Slimmed TEXT for EVENT; ST is the per-session dict of what was already said (updated in place)."""
    if not text or MARK not in text:
        return text
    if event == 'SessionStart':
        st.clear()
    prefix, ns = notices(text)
    out = []
    for n in ns:
        for rx, rep in REWRITE:
            n = rx.sub(rep, n)
        m = SPLIT_RE.match(n)
        if m:
            n = m.expand(SPLIT_SHORT if st.get('split_full') else SPLIT_FULL)
            st['split_full'] = 1
        if '\n' not in n and DEDUPE.match(n):
            k, v = _key(n)
            if (st.get(k, -1) >= v) if k in ('size', 'grow', 'stay') else (k in st):
                continue
            st[k] = v
        out.append(n)
    one = [n for n in out if '\n' not in n]
    multi = [n for n in out if '\n' in n]
    merged = ''
    if one:  # merge one-line notices: one marker, ' | ' between them
        merged = one[0] + ''.join(' | ' + n[len(MARK):].lstrip(' :') for n in one[1:])
    return '\n'.join(x for x in [prefix.strip(), merged] + multi if x)


def _path(sid, agent=''):
    s = re.sub(r'[^\w.-]', '_', (sid or 'x') + ('-' + agent if agent else ''))[:120]
    return os.path.join(ROOT, 'slim-' + s + '.json')


def live(data, event, text):
    """Hook-side wrapper: per-session state on disk; fail-open."""
    try:
        if not text or MARK not in text or not on():
            return text
        p = _path(data.get('session_id'), data.get('agent_id') or '')
        try:
            st = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            st = {}
        out = slim(event, text, st)
        os.makedirs(ROOT, exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(st, f)
        return out
    except Exception:
        return text
