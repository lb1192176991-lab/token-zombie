#!/usr/bin/env python3
# tz variants: run 2-4 harness variants of one task under hard caps, score each by its locked check, keep the cheapest that passes.
# Pure logic: the paid run is injected as runner(variant) -> result dict, so nothing here calls a model.
# Every result is recorded with tzmeasure. When a result carries 'evidence', P3 tzverify.verify(claim, evidence) decides success.
# The winner's lesson is saved through P5 tzremember.remember (and still appended to lessons.jsonl; lessons() reads the old file).
# Usage: tzvariants.py TASK_ID --variants A,B[,C,D] --results RESULTS.json [--json]   (dry run: --dry-run, no model call)
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzmeasure
try:
    from tzverify import verify
except ImportError:
    verify = None
try:
    from tzremember import remember
except ImportError:
    remember = None

MIN_V, MAX_V = 2, 4
DEFAULT_CAPS = {'tokens_per_variant': 300_000}


def _tokens(r):
    return (r.get('in_tok') or 0) + (r.get('out_tok') or 0)


def pick(results):
    """Cheapest passing variant. Cost = cost_usd when given, else tokens. Ties keep input order. No pass = winner None."""
    ok = [r for r in results if r.get('success') and not r.get('over_cap')]
    if not ok:
        return {'winner': None, 'reason': 'no variant passed the locked check under the caps', 'passing': []}
    key = lambda r: (r.get('cost_usd') if r.get('cost_usd') is not None else _tokens(r))
    best = min(ok, key=key)  # min() keeps the first of equal keys
    return {'winner': best['variant'], 'reason': 'cheapest passing variant', 'passing': [r['variant'] for r in ok]}


def run(task_id, variants, runner, caps=None):
    """Run each variant once (stops early only on a variant that exceeds the per-variant token cap). Returns {'results','pick'}."""
    if not MIN_V <= len(variants) <= MAX_V:
        raise ValueError(f'need {MIN_V}-{MAX_V} variants, got {len(variants)}')
    caps = {**DEFAULT_CAPS, **(caps or {})}
    results = []
    for v in variants:
        r = dict(runner(v))
        r['variant'] = v
        if verify and isinstance(r.get('evidence'), dict):
            r['verify'] = verify(r.get('claim') or f'{task_id}/{v} passes', r['evidence'])
            r['success'] = r['verify']['ok'] and r.get('success', True) is not False
        r['over_cap'] = _tokens(r) > caps['tokens_per_variant']
        if r['over_cap']:
            r['success'] = False
        results.append(r)
        tzmeasure.append(task_id=task_id, variant=v, model=r.get('model'), in_tok=r.get('in_tok'), out_tok=r.get('out_tok'),
                         cost_usd=r.get('cost_usd'), latency_s=r.get('latency_s'), model_calls=r.get('model_calls'),
                         retries=r.get('retries'), success=bool(r.get('success')))
    p = pick(results)
    if p['winner']:
        lesson = {'ts': int(time.time()), 'task_id': task_id, 'winner': p['winner'], 'passing': p['passing']}
        try:
            with open(os.path.join(os.path.dirname(tzmeasure.path()), 'lessons.jsonl'), 'a', encoding='utf-8') as f:
                f.write(json.dumps(lesson) + '\n')
        except OSError:
            pass  # fail open: the measured results above are already saved
        if remember:
            try:
                remember(f'variants-{task_id}', f"variant {p['winner']} won {task_id} (passing: {', '.join(p['passing'])})",
                         ('variants', 'lesson'), root=os.path.dirname(tzmeasure.path()))
            except Exception:
                pass  # fail open: lessons.jsonl above still holds the lesson
    return {'results': results, 'pick': p}


def lessons(task_id=None):
    """Old lessons.jsonl records (kept readable for backward compatibility)."""
    out = []
    try:
        with open(os.path.join(os.path.dirname(tzmeasure.path()), 'lessons.jsonl'), encoding='utf-8') as f:
            for line in f:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if task_id is None or d.get('task_id') == task_id:
                    out.append(d)
    except OSError:
        pass
    return out


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='tz variants')
    ap.add_argument('task_id'); ap.add_argument('--variants', required=True)
    ap.add_argument('--results', help='JSON list of {variant, success, in_tok, out_tok, cost_usd, ...} from earlier measured runs')
    ap.add_argument('--tokens-cap', type=int, default=DEFAULT_CAPS['tokens_per_variant'])
    ap.add_argument('--dry-run', action='store_true'); ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    variants = [v.strip() for v in a.variants.split(',') if v.strip()]
    if not MIN_V <= len(variants) <= MAX_V:
        print(f'tz variants: give {MIN_V}-{MAX_V} variants', file=sys.stderr); return 2
    if a.dry_run:
        plan = dict(task_id=a.task_id, variants=variants, tokens_per_variant_cap=a.tokens_cap,
                    worst_case_tokens=a.tokens_cap * len(variants), runs_nothing=True, needs_owner_ok=True)
        print(json.dumps(plan, indent=1) if a.json else json.dumps(plan))
        return 0
    if not a.results:
        print('tz variants: no --results given; paid runs need owner OK (use --dry-run for the plan)', file=sys.stderr); return 2
    recorded = {r['variant']: r for r in json.load(open(a.results, encoding='utf-8'))}
    missing = [v for v in variants if v not in recorded]
    if missing:
        print('tz variants: no measured result for ' + ', '.join(missing), file=sys.stderr); return 2
    out = run(a.task_id, variants, lambda v: recorded[v], {'tokens_per_variant': a.tokens_cap})
    print(json.dumps(out['pick']) if a.json else f"winner: {out['pick']['winner']} ({out['pick']['reason']}) [MEASURED inputs]")
    return 0 if out['pick']['winner'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
