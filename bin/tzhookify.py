#!/usr/bin/env python3
"""`tz hookify`: markdown rule files (non-hook half of hookify-style rules; stdlib). Clean-room from the public README of
anthropics/claude-plugins-official hookify (Apache-2.0); no code copied. Rules: <project>/.claude/hookify.NAME.local.md
  ---\nname: x\nenabled: true\nevent: bash|file|prompt|stop|all\npattern: REGEX\naction: warn|block\nconditions:\n  - field: command\n    operator: regex_match|contains|equals|not_contains|starts_with|ends_with\n    pattern: ...\n---\nmessage
CLI: tz hookify new NAME EVENT PATTERN [warn|block] [message...] | list | test NAME TEXT | on NAME | off NAME
evaluate(event, fields, dir) is for a hook to call (see docs/HOOK-SNIPPETS.md); this module registers no hook itself."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import glob, os, re, sys

FIELD = {'bash': 'command', 'file': 'content', 'prompt': 'user_prompt', 'stop': 'transcript'}
OPS = {'regex_match': lambda t, p: re.search(p, t) is not None, 'contains': lambda t, p: p in t, 'equals': lambda t, p: t == p,
       'not_contains': lambda t, p: p not in t, 'starts_with': lambda t, p: t.startswith(p), 'ends_with': lambda t, p: t.endswith(p)}


def _dir(d=None):
    return os.path.join(d or os.getcwd(), '.claude')


def parse(path):
    """-> dict(name, enabled, event, action, conditions[(field, op, pat)], message) or None."""
    try:
        s = open(path, encoding='utf-8').read()
        m = re.match(r'---\n(.*?)\n---\n?(.*)', s, re.S)
        if not m:
            return None
        r, conds, cur = {'conditions': []}, False, None
        for ln in m.group(1).splitlines():
            if re.match(r'\s*-\s*field:', ln):
                cur = {'field': ln.split(':', 1)[1].strip()}; r['conditions'].append(cur); conds = True
            elif conds and cur is not None and re.match(r'\s+\w+:', ln):
                k, v = ln.split(':', 1); cur[k.strip()] = v.strip()
            elif ':' in ln and not ln.startswith(' '):
                k, v = ln.split(':', 1); r[k.strip()] = v.strip(); conds = k.strip() == 'conditions'
        if r.get('pattern'):
            r['conditions'].append({'field': '', 'operator': 'regex_match', 'pattern': r['pattern']})
        return {'name': r.get('name') or os.path.basename(path), 'enabled': r.get('enabled', 'true').lower() != 'false',
                'event': r.get('event', 'all'), 'action': 'block' if r.get('action') == 'block' else 'warn',
                'conditions': r['conditions'], 'message': m.group(2).strip(), 'path': path}
    except Exception:
        return None


def rules(d=None):
    return [r for r in (parse(p) for p in sorted(glob.glob(os.path.join(_dir(d), 'hookify.*.local.md')))) if r]


def match(rule, event, fields):
    """True when the rule is on, fits the event and ALL conditions match. fields: {'command':..,'file_path':..,'content':..}."""
    if not rule['enabled'] or rule['event'] not in ('all', event):
        return False
    try:
        for c in rule['conditions']:
            f = c.get('field') or FIELD.get(event, 'command')
            if not OPS.get(c.get('operator', 'regex_match'), OPS['regex_match'])(str(fields.get(f, '')), c.get('pattern', '')):
                return False
        return bool(rule['conditions'])
    except re.error:
        return False


def evaluate(event, fields, d=None):
    """-> (block: bool, message: str) over every matching rule. Fails open (no rules / error -> (False, ''))."""
    try:
        hit = [r for r in rules(d) if match(r, event, fields)]
        return any(r['action'] == 'block' for r in hit), '\n'.join('[%s] %s' % (r['name'], r['message']) for r in hit)
    except Exception:
        return False, ''


def _set(name, on, d):
    p = os.path.join(_dir(d), 'hookify.%s.local.md' % name)
    s = open(p, encoding='utf-8').read()
    open(p, 'w', encoding='utf-8').write(re.sub(r'(?m)^enabled:.*$', 'enabled: %s' % str(on).lower(), s, 1))


def main(argv):
    c, a = (argv[0] if argv else 'list'), argv[1:]
    try:
        if c == 'new' and len(a) >= 3:
            name = re.sub(r'[^\w-]', '-', a[0])
            act = 'block' if len(a) > 3 and a[3] == 'block' else 'warn'
            msg = ' '.join(a[4:] if len(a) > 3 and a[3] in ('warn', 'block') else a[3:]) or 'Rule %s matched.' % name
            if a[1] not in ('bash', 'file', 'prompt', 'stop', 'all'):
                print('event must be bash|file|prompt|stop|all'); return 2
            re.compile(a[2])
            os.makedirs(_dir(), exist_ok=True)
            p = os.path.join(_dir(), 'hookify.%s.local.md' % name)
            open(p, 'w', encoding='utf-8').write('---\nname: %s\nenabled: true\nevent: %s\npattern: %s\naction: %s\n---\n%s\n' % (name, a[1], a[2], act, msg))
            print('saved', p)
        elif c == 'list':
            for r in rules():
                print('%-3s %-20s %-6s %-5s %s' % ('on' if r['enabled'] else 'off', r['name'], r['event'], r['action'], r['message'][:50].replace('\n', ' ')))
        elif c == 'test' and len(a) >= 2:
            for r in rules():
                if r['name'] == a[0]:
                    f = {k: ' '.join(a[1:]) for k in ('command', 'content', 'user_prompt', 'transcript', 'file_path')}
                    print('match' if match(r, r['event'] if r['event'] != 'all' else 'bash', f) else 'no match'); return 0
            print('no such rule'); return 1
        elif c in ('on', 'off') and a:
            _set(a[0], c == 'on', None); print(c, a[0])
        else:
            print('usage: tz hookify new NAME EVENT PATTERN [warn|block] [message] | list | test NAME TEXT | on NAME | off NAME'); return 2
    except (re.error, OSError) as e:
        print('error:', e); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
