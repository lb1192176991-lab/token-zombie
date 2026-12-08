#!/usr/bin/env python3
# Automatic triggers (TZ absorb): small, fail-open hooks around the part modules, called by tz-guard.py.
# Each returns '' when off, not needed, or on any error. Local only: no model call, no network, no writes outside ~/.claude/token-zombie.
# Off switches: TZ_TRIGGERS=0 (all), or TZ_FEAT_<NAME>=0 / config features.<name>=0 for one:
#   trig_memory (task-start recall), trig_setup (first-open setup tips), trig_advisor (once per machine),
#   trig_fallback (near-limit Codex offer), trig_verify (Stop: claimed files exist), trig_brief_rules (subagent rules),
#   trig_remember (Stop: decision/lesson lines of a fresh handoff -> tzremember), trig_minimal (easy prompt -> minimal hint),
#   trig_cachealign (changed CLAUDE.md with volatile text -> warn), trig_cleanrules (code project -> suggest tz cleanrules on).
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

NAMES = ('trig_memory', 'trig_setup', 'trig_advisor', 'trig_fallback', 'trig_verify', 'trig_brief_rules',
         'trig_remember', 'trig_minimal', 'trig_cachealign', 'trig_cleanrules')
STOP = set('this that with from have what when where which there their about would could should into your them then than they will just make need want also only some more like does done please file files code'.split())
MEM_MAX = 300


def on(name):
    if os.environ.get('TZ_TRIGGERS', '1').strip() in ('0', 'off', 'false'):
        return False
    try:
        import tzlib
        if name not in tzlib.FEATURES:  # default on unless switched off
            e = os.environ.get('TZ_FEAT_' + name.upper())
            if e is not None:
                return e.strip() not in ('0', '', 'off', 'false')
            f = tzlib._conf.get('features') if isinstance(tzlib._conf.get('features'), dict) else {}
            return tzlib.mode() != 'off' and bool(f.get(name, 1))
        return tzlib.feature(name)
    except Exception:
        return True


def _state_dir():
    d = os.path.expanduser('~/.claude/token-zombie/triggers')
    os.makedirs(d, exist_ok=True)
    return d


def _once(key, ttl=None):
    """True the first time KEY is seen (or after ttl seconds); records it."""
    p = os.path.join(_state_dir(), re.sub(r'[^\w.-]', '_', key)[:120])
    try:
        if os.path.exists(p) and (ttl is None or time.time() - os.path.getmtime(p) < ttl):
            return False
        open(p, 'w', encoding='utf-8').write(str(int(time.time())))
        return True
    except OSError:
        return False


def memory(data):
    """Top 3 relevant project notes (tzremember), <= MEM_MAX chars, each note once per session."""
    if not on('trig_memory'):
        return ''
    try:
        import tzremember
        root = data.get('cwd') or os.getcwd()
        if not os.path.isdir(tzremember.memory_dir(root)):
            return ''  # no notes: no index read, no cost
        words = {w for w in re.findall(r'[a-z]\w{3,}', (data.get('prompt') or '').lower()) if w not in STOP}
        if len(words) < 2:
            return ''
        sid = data.get('session_id', 'x')
        out = []
        for h in tzremember.recall(' '.join(sorted(words)), k=6, root=root):
            hay = ((h.get('heading') or '') + ' ' + (h.get('snippet') or '')).lower()
            if sum(w in hay for w in words) < 2 or not _once('mem-%s-%s' % (sid, h.get('id'))):
                continue  # weak match or already shown this session
            out.append('%s: %s' % (os.path.basename(h.get('source') or ''), ' '.join((h.get('snippet') or '').split())))
            if len(out) == 3:
                break
        if not out:
            return ''
        s = 'TOKEN ZOMBIE memory: ' + ' | '.join(out)
        return s[:MEM_MAX - 3] + '...' if len(s) > MEM_MAX else s
    except Exception:
        return ''


def setup(data):
    """First time a project folder is opened: setup suggestions (tzcapabilitiesrec), print only."""
    if not on('trig_setup'):
        return ''
    try:
        root = os.path.realpath(data.get('cwd') or os.getcwd())
        if root == os.path.realpath(os.path.expanduser('~')) or not any(
                os.path.exists(os.path.join(root, m)) for m in ('.git', 'package.json', 'pyproject.toml', 'CLAUDE.md')):
            return ''
        if not _once('setup-' + root):
            return ''
        import tzcapabilitiesrec
        r = tzcapabilitiesrec.recommend(root)
        s = ('TOKEN ZOMBIE setup (first open, nothing changed): signals %s; keep %d skill(s), %d park candidate(s). '
             'Details: tz capabilitiesrec %s' % (', '.join(r['signals']) or 'none', len(r['skills']), len(r['park']), root))
        if r.get('cleanrules') and on('trig_cleanrules'):
            s += ' ' + r['cleanrules']
        return s
    except Exception:
        return ''


def advisor(data=None):
    """Once per machine: model-setup items that fail (tzadvisor.check)."""
    if not on('trig_advisor') or not _once('advisor-machine'):
        return ''
    try:
        import tzadvisor
        bad = [i for i, ok, _ in tzadvisor.check() if ok is False]
        return ('TOKEN ZOMBIE advisor (once): not set: %s. Review with tz advisor check; apply with tz advisor apply --yes.'
                % ', '.join(bad)) if bad else ''
    except Exception:
        return ''


def fallback(data):
    """Plan usage near the limit (local statusline reading): offer the Codex/opencode handoff, at most once per 3 h."""
    if not on('trig_fallback'):
        return ''
    try:
        import tzfallback
        p = tzfallback.plan(data.get('prompt') or '')
        if p.get('action') != 'handoff' or not _once('fallback', ttl=3 * 3600):
            return ''
        return 'TOKEN ZOMBIE fallback: %s. Offer the owner: tz fallback --run "TASK" (asks first; nothing sent yet).' % p['reason']
    except Exception:
        return ''


PATH_RE = re.compile(r'(?:(?<=\s)|(?<=^)|(?<=[`(\'"]))((?:/|~/)[\w.@+-]+(?:/[\w.@+-]+)+)', re.M)


def verify(data):
    """Stop: a done claim that names absolute files that do not exist -> one warning line (tzverify)."""
    if not on('trig_verify'):
        return ''
    try:
        import tzclaim, tzverify
        text = data.get('last_assistant_message') or ''
        if not text or not tzclaim.claim(text.replace('`', '')):
            return ''
        files = []
        for f in PATH_RE.findall(text):
            f = os.path.expanduser(f.rstrip('.,:;)'))
            if f not in files and '.' in os.path.basename(f):
                files.append(f)
        if not files:
            return ''
        r = tzverify.verify('done', {'no_test_reason': 'tests checked by unverified_claim', 'files': files[:20], 'cwd': '/'})
        miss = [x for x in r['reasons'] if x.startswith('file missing')]
        return ('TOKEN ZOMBIE verify: reply claims done but %s. Check before reporting done.' % '; '.join(miss[:3])) if miss else ''
    except Exception:
        return ''


def brief_rules(data=None):
    """SubagentStart: the owner's never-cancel and no-paid rules (tzbriefrule)."""
    if not on('trig_brief_rules'):
        return ''
    try:
        import tzbriefrule
        return ' '.join(tzbriefrule.RULES)
    except Exception:
        return ''


KEEP_RE = re.compile(r'\b(decid\w*|decision|lesson|learn\w*|rule|never|always|do not|don\'t|must|owner wants)\b', re.I)
REM_MAX = 5


def _handoff_files(cwd):
    """Handoff/continuation files of this project: integrity HANDOFF + DECISIONS, today's daily handoff."""
    return [os.path.join(cwd, 'docs', 'HANDOFF.md'), os.path.join(cwd, 'docs', 'DECISIONS.md'),
            os.path.join(cwd, 'handoffs', time.strftime('%Y-%m-%d') + '.md')]


def remember(data):
    """Stop / handoff save: decision and lesson lines of a handoff file changed since the last run -> tzremember notes.
    Extracts from existing text only (no model call); one note per line key, so a repeat replaces instead of duplicating."""
    if not on('trig_remember') or data.get('agent_id'):
        return 0
    try:
        cwd = os.path.realpath(data.get('cwd') or os.getcwd())
        if cwd == os.path.realpath(os.path.expanduser('~')):
            return 0
        import tzremember
        n, seen = 0, set()
        for f in _handoff_files(cwd):
            try:
                st = os.stat(f)
            except OSError:
                continue
            if st.st_size > 200000 or not _once('rem-%s-%d-%d' % (f, int(st.st_mtime), st.st_size)):
                continue  # unchanged since the last run: no read
            for line in open(f, encoding='utf-8', errors='ignore').read().splitlines()[-200:]:
                t = re.sub(r'^[\s#>*|-]+|\s+$', '', line)
                t = re.sub(r'^\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?\s*', '', t)
                if not (25 <= len(t) <= 300) or not KEEP_RE.search(t) or t.lower().startswith(('decisions:', 'next action')):
                    continue
                key = 'auto ' + ' '.join(re.findall(r'[a-z0-9]+', t.lower())[:8])
                if key in seen:
                    continue
                seen.add(key)
                p = os.path.join(tzremember.memory_dir(cwd), tzremember._slug(key) + '.md')
                if os.path.isfile(p) and open(p, encoding='utf-8').read().startswith(t):
                    continue  # same note already saved
                if tzremember.remember(key, t, ('auto', 'handoff'), root=cwd).get('ok'):
                    n += 1
                if n >= REM_MAX:
                    return n
        return n
    except Exception:
        return 0


def minimal(data):
    """Easy prompt (tz classify QUICK + minimal_check fits) -> one short minimal-profile hint, once per session."""
    if not on('trig_minimal'):
        return ''
    try:
        p = data.get('prompt') or ''
        if not p.strip() or len(p) > 400:
            return ''
        import tzopt
        if tzopt.classify(p)[0] != 'QUICK':
            return ''
        import tzcapabilitiesrec
        if not tzcapabilitiesrec.minimal_check(p)['fits'] or not _once('min-%s' % data.get('session_id', 'x')):
            return ''
        return 'TOKEN ZOMBIE minimal: easy task: one tool, read only what it needs, smallest edit, one check, short reply (tz minimal).'
    except Exception:
        return ''


def cachealign(data):
    """Project/user CLAUDE.md changed since the last check and holds volatile text -> one warning line (tzcachealign)."""
    if not on('trig_cachealign'):
        return ''
    try:
        import tzcachealign
        cwd = data.get('cwd') or os.getcwd()
        out = []
        for f in (os.path.join(cwd, 'CLAUDE.md'), os.path.expanduser('~/.claude/CLAUDE.md')):
            try:
                st = os.stat(f)
            except OSError:
                continue
            if st.st_size > 65536 or not _once('ca-%s-%d-%d' % (os.path.realpath(f), int(st.st_mtime), st.st_size)):
                continue  # big or unchanged: skip (keeps the prompt hook cheap)
            hits = tzcachealign.scan(open(f, encoding='utf-8', errors='ignore').read())
            if hits:
                out.append('%s line %s (%s)' % (f, ','.join(str(h['line']) for h in hits[:3]), hits[0]['kind']))
        return ('TOKEN ZOMBIE cachealign: volatile text breaks the prompt cache in %s; move it below the stable text (tz cachealign FILE).'
                % '; '.join(out)) if out else ''
    except Exception:
        return ''


def prompt(data):
    """UserPromptSubmit: joined lines of the prompt-time triggers."""
    return '\n'.join(x for x in (advisor(data), setup(data), fallback(data), memory(data), minimal(data), cachealign(data)) if x)


if __name__ == '__main__':
    d = json.loads(sys.stdin.read() or '{}')
    print({'Stop': lambda x: (remember(x), verify(x))[1], 'SubagentStart': brief_rules}.get(d.get('hook_event_name'), prompt)(d))
