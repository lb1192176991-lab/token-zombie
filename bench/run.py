#!/usr/bin/env python3
"""TZ public benchmark: the same local inputs with and without TOKEN ZOMBIE. Local only: no network, no model calls.
  python3 bench/run.py [--out DIR] [--corpus DIR] [--rounds N]   run everything, write raw results to DIR
  python3 bench/run.py --compare DIR_A DIR_B                     check that two runs reproduce
Baseline ("without TZ") = the tool output the model would see with no hook: the input, unchanged.
TZ = the output after the real hook command from hooks/hooks.json (or `tz logc`), run as a separate process like Claude Code does.
Hooks run with HOME set to a fresh folder inside DIR, so the user's own ~/.claude state is never read or changed."""
import collections, csv, hashlib, json, os, platform, re, shutil, statistics, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(ROOT, 'bin')
TZPY = ['sh', os.path.join(BIN, 'tzpy')]
GUARD = TZPY + [os.path.join(BIN, 'tz-guard.py')]
# an oracle independent of tzlogc's own is_error(): a line the model must still see after trimming
ERR = re.compile(r'(?i)\b(error|err!|fail(ed|ure|ures)?|fatal|panic|exception|traceback)\b|✕|●|segmentation fault|caused by')
FALSE_POS = '-Wno-error='  # a compiler flag that names "error"; the oracle matches it but it is not an error line
RID = re.compile(r'tz recall ([0-9a-f]{10})')
EST = 'ESTIMATE: tokens = ceil(chars/4), a heuristic, not the Claude tokenizer'


def machine():
    def sh(c):
        try:
            return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception:
            return ''
    cpu = sh('sysctl -n machdep.cpu.brand_string') or sh("grep -m1 'model name' /proc/cpuinfo | cut -d: -f2")
    mem = sh('sysctl -n hw.memsize') or sh("awk '/MemTotal/{print $2*1024}' /proc/meminfo")
    return {'platform': platform.platform(), 'machine': platform.machine(), 'cpu': cpu, 'cores': os.cpu_count(),
            'mem_bytes': int(mem or 0), 'python': sys.version.split()[0], 'load_avg_start': list(os.getloadavg()),
            'git_commit': sh(f'git -C "{ROOT}" rev-parse HEAD'), 'git_dirty': bool(sh(f'git -C "{ROOT}" status --porcelain -- bin hooks bench')),
            'started_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}


def proc(cmd, data, env):
    """Run one process with stdin=data. Returns (stdout bytes, wall s, cpu s, peak RSS MiB). rusage via os.wait4."""
    with tempfile.TemporaryFile() as fin, tempfile.TemporaryFile() as fout:
        fin.write(data); fin.seek(0)
        t = time.perf_counter()
        p = subprocess.Popen(cmd, stdin=fin, stdout=fout, stderr=subprocess.DEVNULL, env=env, cwd=ROOT)
        _, status, ru = os.wait4(p.pid, 0)
        wall = time.perf_counter() - t
        p.returncode = os.waitstatus_to_exitcode(status)
        fout.seek(0)
        rss = ru.ru_maxrss / (1024 * 1024 if sys.platform == 'darwin' else 1024)  # macOS bytes, Linux KiB
        return fout.read(), wall, ru.ru_utime + ru.ru_stime, rss


def payload(event, sid, **kw):
    # tool_use_id differs per call as in Claude Code; tz-guard skips a byte-identical payload as a duplicate registration
    return json.dumps(dict(hook_event_name=event, session_id=sid, cwd=ROOT, transcript_path='', tool_use_id='toolu_' + sid, **kw)).encode()


def hook_text(out, key):
    """The text the model sees after the hook: updatedToolOutput if the hook changed it, else None."""
    try:
        r = json.loads(out)['hookSpecificOutput']['updatedToolOutput']
        return r['file']['content'] if key == 'read' else r['stdout']
    except Exception:
        return None


def err_lines(text):
    """Every error line (stripped), one entry per occurrence, known false positive excluded."""
    return [ln.strip() for ln in text.replace('\r', '\n').split('\n') if ERR.search(ln) and FALSE_POS not in ln]


def errors(text):
    return set(err_lines(text))


def err_occ_kept(text, seen):
    """Per occurrence: an error line that appears k times in the input and j times in the output counts min(k, j) kept.
    Counting distinct strings instead overstates retention: a repeated line hidden in the middle looks kept when a copy survives."""
    a, b = collections.Counter(err_lines(text)), collections.Counter(err_lines(seen))
    return sum(a.values()), sum(min(n, b[e]) for e, n in a.items())


def tok(n):
    return -(-n // 4)


def workload(kind, name, text, env, path):
    if kind == 'posttool_bash':
        out, *m = proc(GUARD, payload('PostToolUse', 'b-' + name, tool_name='Bash', tool_input={'command': 'make test'},
                                      tool_response={'stdout': text, 'stderr': '', 'interrupted': False}), env)
        new = hook_text(out, 'bash')
    elif kind == 'posttool_read':
        f = {'filePath': path, 'content': text, 'numLines': text.count('\n') + 1, 'startLine': 1, 'totalLines': text.count('\n') + 1}
        out, *m = proc(GUARD, payload('PostToolUse', 'r-' + name, tool_name='Read', tool_input={'file_path': path},
                                      tool_response={'type': 'text', 'file': f}), env)
        new = hook_text(out, 'read')
    else:  # logc: the explicit `tz logc FILE` command; prints the input unchanged when it does not compress
        out, *m = proc(TZPY + [os.path.join(BIN, 'tzlogc.py'), path], b'', env)
        new = out.decode('utf-8', 'replace')
        new = None if new == text else new
    seen = text if new is None else new
    rid = (RID.search(seen) or [None, ''])[1] if new is not None else ''
    exact = store = ''
    if rid:  # recall check right away: the store keeps only the last 200 originals
        got = proc(TZPY + [os.path.join(BIN, 'tz'), 'recall', rid], b'', env)[0]
        exact = int(got == (text + '\n').encode())
        try:  # the stored original itself, byte for byte
            store = int(open(os.path.join(env['HOME'], '.claude', 'token-zombie', 'recall', rid + '.txt'), 'rb').read() == text.encode())
        except OSError:
            store = 0
    errs = errors(text)
    kept = sum(1 for e in errs if e in seen)
    occ, occ_kept = err_occ_kept(text, seen)
    return {'input': name, 'workload': kind, 'chars_in': len(text), 'chars_out': len(seen), 'est_tok_in': tok(len(text)),
            'est_tok_out': tok(len(seen)), 'changed': int(new is not None), 'has_cr': int('\r' in text), 'err_lines': len(errs), 'err_kept': kept,
            'err_occ': occ, 'err_occ_kept': occ_kept,
            'recall_id': rid, 'recall_exact': exact, 'store_exact': store, 'out_sha': hashlib.sha256(seen.encode()).hexdigest()[:16],
            'wall_ms': round(m[0] * 1000, 2), 'cpu_ms': round(m[1] * 1000, 2), 'rss_mib': round(m[2], 1)}


def latency_suite(env, rounds, big):
    small = {'stdout': 'ok\n', 'stderr': '', 'interrupted': False}
    cases = {
        'floor: sh -c :': (['sh', '-c', ':'], b''),
        'floor: python3 -c pass': (['python3', '-c', 'pass'], b''),
        'SessionStart tz-start.py': (TZPY + [os.path.join(BIN, 'tz-start.py')], payload('SessionStart', 'lat', source='startup')),
        'UserPromptSubmit tz-guard': (GUARD, payload('UserPromptSubmit', 'lat', prompt='fix the failing test in src/app.py')),
        'PreToolUse Bash tz-guard': (GUARD, payload('PreToolUse', 'lat', tool_name='Bash', tool_input={'command': 'ls -la'})),
        'PostToolUse Bash small tz-guard': (GUARD, payload('PostToolUse', 'lat', tool_name='Bash', tool_input={'command': 'ls'}, tool_response=small)),
        'PostToolUse Bash 10k-line tz-guard': (GUARD, payload('PostToolUse', 'lat', tool_name='Bash', tool_input={'command': 'make'},
                                                          tool_response={'stdout': big, 'stderr': '', 'interrupted': False})),
        'PostToolUse Bash small te-hook': ([os.path.join(ROOT, 'third_party', 'tokeneconomizer', 'scripts', 'te-hook')],
                                           payload('PostToolUse', 'lat', tool_name='Bash', tool_input={'command': 'ls'}, tool_response=small)),
    }
    rows = []
    for r in range(-1, rounds):  # round -1: unrecorded warm-up. One session, new tool_use_id per round (mid-session path); interleaved
        for name, (cmd, data) in cases.items():
            _, w, c, m = proc(cmd, data.replace(b'toolu_lat', b'toolu_lat%d' % r), env)
            if r < 0:
                continue
            rows.append({'case': name, 'round': r, 'wall_ms': round(w * 1000, 3), 'cpu_ms': round(c * 1000, 3), 'rss_mib': round(m, 2)})
    return rows


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else 0


def stats(xs):
    return {'n': len(xs), 'p50': round(pct(xs, .5), 2), 'p95': round(pct(xs, .95), 2), 'mean': round(statistics.fmean(xs), 2) if xs else 0}


def summarize(rows, lat):
    s = {'token_note': EST, 'err_note': f'error lines: independent regex oracle, lines containing {FALSE_POS!r} excluded; '
         'err_lines/err_kept count distinct lines per input, err_occ/err_occ_kept count every occurrence (headline)',
         'pct_note': 'nearest rank: sorted[round(p*(n-1))], Python round-half-to-even; n=100: P50 = 51st smallest, P95 = 95th',
         'workloads': {}, 'hooks': {}}
    for kind in sorted({r['workload'] for r in rows}):
        rs = [r for r in rows if r['workload'] == kind]
        ch = [r for r in rs if r['changed']]
        cin, cout = sum(r['chars_in'] for r in rs), sum(r['chars_out'] for r in rs)
        s['workloads'][kind] = {
            'inputs': len(rs), 'changed': len(ch), 'chars_in': cin, 'chars_out': cout,
            'est_tok_in': sum(r['est_tok_in'] for r in rs), 'est_tok_out': sum(r['est_tok_out'] for r in rs),
            'saved_pct_all': round(100 * (1 - cout / cin), 2) if cin else 0,
            'ratio_changed_median': round(statistics.median(r['chars_out'] / r['chars_in'] for r in ch), 4) if ch else None,
            'err_lines': sum(r['err_lines'] for r in rs), 'err_kept': sum(r['err_kept'] for r in rs),
            'err_occ': sum(r['err_occ'] for r in rs), 'err_occ_kept': sum(r['err_occ_kept'] for r in rs),
            'err_lines_changed_only': sum(r['err_lines'] for r in ch), 'err_kept_changed_only': sum(r['err_kept'] for r in ch),
            'recall_checked': sum(1 for r in rs if r['recall_id']), 'recall_exact': sum(1 for r in rs if r['recall_exact'] == 1),
            'store_exact': sum(1 for r in rs if r['store_exact'] == 1), 'inputs_with_cr': sum(1 for r in rs if r['has_cr']),
            'wall_ms': stats([r['wall_ms'] for r in rs]), 'cpu_ms': stats([r['cpu_ms'] for r in rs]),
            'rss_mib_max': max(r['rss_mib'] for r in rs)}
    for case in dict.fromkeys(r['case'] for r in lat):
        rs = [r for r in lat if r['case'] == case]
        s['hooks'][case] = {'wall_ms': stats([r['wall_ms'] for r in rs]), 'cpu_ms': stats([r['cpu_ms'] for r in rs]),
                            'rss_mib_max': max(r['rss_mib'] for r in rs)}
    return s


DET = ('input', 'workload', 'chars_in', 'chars_out', 'est_tok_in', 'est_tok_out', 'changed', 'err_lines', 'err_kept', 'err_occ', 'err_occ_kept',
       'recall_id', 'recall_exact', 'store_exact', 'has_cr', 'out_sha')


def compare(a, b):
    da, db = (json.load(open(os.path.join(d, 'deterministic.json'))) for d in (a, b))
    same = da == db
    print('deterministic results identical:', same)
    # real_* logs are outputs of local git/python, so they differ across machines even when TZ behaves the same
    fixed = [[r for r in d if not r['input'].startswith('real_')] for d in (da, db)]
    print(f'identical without machine-dependent real_* logs ({len(fixed[0])} rows):', fixed[0] == fixed[1])
    if not same:
        for x, y in zip(da, db):
            if x != y:
                print('  differs:', x, '\n           ', y)
    sa, sb = (json.load(open(os.path.join(d, 'summary.json'))) for d in (a, b))
    print(f"{'hook case':40} {'P50 A':>8} {'P50 B':>8} {'diff':>7}   {'P95 A':>8} {'P95 B':>8}")
    for k, v in sa['hooks'].items():
        w = sb['hooks'].get(k, {}).get('wall_ms', {})
        p, q = v['wall_ms']['p50'], w.get('p50', 0)
        print(f"{k:40} {p:8.1f} {q:8.1f} {100 * (q - p) / p:+6.1f}%   {v['wall_ms']['p95']:8.1f} {w.get('p95', 0):8.1f}")
    return 0 if same or fixed[0] == fixed[1] else 1


def main(argv):
    if argv[:1] == ['--compare'] and len(argv) == 3:
        return compare(argv[1], argv[2])
    opt = {'--out': os.path.join(ROOT, 'bench', 'results', time.strftime('run-%Y%m%d-%H%M%S')), '--corpus': '', '--rounds': '100'}
    for i in range(0, len(argv), 2):
        if argv[i] not in opt or i + 1 >= len(argv):
            print(__doc__); return 2
        opt[argv[i]] = argv[i + 1]
    out = os.path.abspath(opt['--out'])
    work = tempfile.mkdtemp(prefix='tzbench-')  # corpus + isolated HOME; deleted at the end
    home = os.path.join(work, 'home')
    os.makedirs(home)
    env = {'HOME': home, 'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'LANG': 'en_US.UTF-8', 'CLAUDE_PLUGIN_ROOT': ROOT,
           'TZ_FRESH_BG': '0'}
    os.makedirs(out, exist_ok=True)
    info = machine()
    t0 = time.time()
    sys.path.insert(0, os.path.join(ROOT, 'bench'))
    import make_corpus
    corpus = os.path.join(work, 'corpus')
    make_corpus.main(corpus)
    logs = opt['--corpus'] or os.path.join(corpus, 'logs')
    rows = []
    for f in sorted(os.listdir(logs)):
        p = os.path.join(logs, f)
        text = open(p, encoding='utf-8', newline='').read()
        for kind in ('posttool_bash', 'logc'):
            rows.append(workload(kind, f, text, env, p))
    reads = os.path.join(corpus, 'reads')
    for f in sorted(os.listdir(reads)):
        p = os.path.join(reads, f)
        rows.append(workload('posttool_read', f, open(p, encoding='utf-8', newline='').read(), env, p))
    big = open(os.path.join(corpus, 'logs', 'syn_big_10000.txt'), encoding='utf-8', newline='').read()
    lat = latency_suite(env, int(opt['--rounds']), big)
    info['seconds_total'] = round(time.time() - t0, 1)
    info['load_avg_end'] = list(os.getloadavg())
    info['corpus'] = opt['--corpus'] or 'bench/make_corpus.py (generated, deterministic)'
    info['corpus_sha256'] = hashlib.sha256(b''.join(open(os.path.join(logs, f), 'rb').read() for f in sorted(os.listdir(logs)))).hexdigest()
    with open(os.path.join(out, 'per_input.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(os.path.join(out, 'latency_samples.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(lat[0])); w.writeheader(); w.writerows(lat)
    det = [{k: r[k] for k in DET} for r in rows]
    json.dump(det, open(os.path.join(out, 'deterministic.json'), 'w'), indent=0)
    s = summarize(rows, lat)
    s['deterministic_sha256'] = hashlib.sha256(json.dumps(det).encode()).hexdigest()
    json.dump(s, open(os.path.join(out, 'summary.json'), 'w'), indent=1)
    json.dump(info, open(os.path.join(out, 'machine.json'), 'w'), indent=1)
    with open(os.path.join(out, 'commands.txt'), 'w') as fh:
        # repo-relative, no local paths: these files are committed as raw results
        rel = lambda x: x.replace(home, '<temp HOME>').replace(ROOT + os.sep, '').replace(ROOT, '.')
        fh.write(rel(f"cd <repo root>\npython3 bench/run.py {' '.join(argv)}\n# hook env: {json.dumps({k: v for k, v in env.items() if k != 'PATH'})}\n"
                     f"# hook commands: {' '.join(GUARD)} | {' '.join(TZPY)} bin/tz-start.py | third_party/tokeneconomizer/scripts/te-hook"
                     f" | {' '.join(TZPY)} bin/tzlogc.py FILE | {' '.join(TZPY)} bin/tz recall ID\n"))
    shutil.rmtree(work, ignore_errors=True)
    for k, v in s['workloads'].items():
        print(f"{k:14} inputs {v['inputs']:4} changed {v['changed']:4} chars {v['chars_in']:>9} -> {v['chars_out']:>9} "
              f"({v['saved_pct_all']}% less) error lines kept {v['err_occ_kept']}/{v['err_occ']} (distinct {v['err_kept']}/{v['err_lines']}) recall exact {v['recall_exact']}/{v['recall_checked']} (stored bytes exact {v['store_exact']})")
    for k, v in s['hooks'].items():
        print(f"{k:40} P50 {v['wall_ms']['p50']:7.1f} ms  P95 {v['wall_ms']['p95']:7.1f} ms  CPU {v['cpu_ms']['p50']:6.1f} ms  RSS {v['rss_mib_max']:5.1f} MiB")
    print('results:', out, ' deterministic sha256:', s['deterministic_sha256'][:16], f" ({info['seconds_total']} s)")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
