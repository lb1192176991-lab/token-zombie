#!/usr/bin/env python3
# Measure record for every tz-absorb part: one JSON line per run in ~/.claude/token-zombie/measure.jsonl (override: TZ_MEASURE_FILE).
# Fields: ts, task_id, variant, model, in_tok, out_tok, cost_usd, latency_s, model_calls, retries, success. Missing = null.
# Local only: no network, no telemetry. Values are whatever the caller measured; tzmeasure never estimates.
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, sys, time

FIELDS = ('ts', 'task_id', 'variant', 'model', 'in_tok', 'out_tok', 'cost_usd', 'latency_s', 'model_calls', 'retries', 'success')


def path():
    return os.environ.get('TZ_MEASURE_FILE') or os.path.join(os.path.expanduser('~/.claude/token-zombie'), 'measure.jsonl')


def append(**fields):
    bad = sorted(set(fields) - set(FIELDS))
    if bad:
        raise ValueError('unknown measure fields: ' + ', '.join(bad))
    rec = {k: fields.get(k) for k in FIELDS}
    rec['ts'] = rec['ts'] or int(time.time())
    rec['saved'] = True
    try:
        os.makedirs(os.path.dirname(path()), exist_ok=True)
        with open(path(), 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, separators=(',', ':')) + '\n')
    except OSError:
        rec['saved'] = False  # fail open: a full disk must not break a run
    return rec


def read(task_id=None):
    try:
        rows = [json.loads(l) for l in open(path(), encoding='utf-8') if l.strip()]
    except FileNotFoundError:
        return []
    return [r for r in rows if task_id is None or r.get('task_id') == task_id]


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='tz measure')
    ap.add_argument('task_id', nargs='?'); ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    rows = read(a.task_id)
    if a.json:
        print(json.dumps(rows))
        return 0
    print(f'{len(rows)} measure records [MEASURED] in {path()}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
