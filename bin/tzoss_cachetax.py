#!/usr/bin/env python3
"""Keep-warm planner (idea + price table from karanb192/cache-tax, MIT, third_party/cache-tax). Plans only: sends nothing, calls no API.
Usage: tzoss_cachetax.py plan --minutes M --ctx TOKENS [--model opus-5-5] [--every 50] [--ttl 60]
Real pings cost tokens, so keep-warm stays OFF: this prints a plan, and says OFF unless TZ_KEEPWARM=1. Pings are capped (default 4, hard 12)."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import argparse, math, os, sys
# $ per million tokens [cache read, 1h cache write, output]; copied from cache-tax hooks/register.ts, list prices as stated there (unverified here).
PRICES = {'fable-5-2': (0.2, 16, 40), 'opus-5-5': (0.2, 8, 20), 'opus-5': (0.5, 10, 25), 'opus-4-5': (0.5, 10, 25),
          'sonnet-5-5': (0.1, 4, 10), 'sonnet-5': (0.2, 4, 10), 'sonnet-4-6': (0.3, 6, 15), 'haiku-5-5': (0.01, 0.2, 0.5), 'haiku-4-5': (0.1, 2, 5)}
PING_OUT = 20  # shortcut: assumed output tokens per ping, measure when real receipts exist
HARD_CAP = 12


def plan(minutes, ctx, model, every=50, ttl=60, cap=4):
    if model not in PRICES: raise SystemExit('unknown model %r; known: %s' % (model, ', '.join(sorted(PRICES))))
    if min(minutes, ctx, every, ttl) <= 0 or every >= ttl: raise SystemExit('minutes, ctx, every, ttl must be >0 and every < ttl')
    rd, wr, out = PRICES[model]
    cold = ctx * wr / 1e6
    ping = ctx * rd / 1e6 + PING_OUT * out / 1e6
    need = 0 if minutes < ttl else math.ceil((minutes - ttl) / every) + 1
    n = min(need, min(cap, HARD_CAP))
    covered = n * every + ttl >= minutes
    return dict(model=model, ctx=ctx, cold_rewrite_usd=round(cold, 4), ping_usd=round(ping, 4), pings=n, pings_cost_usd=round(n * ping, 4),
                covered=covered, worth_it=covered and n * ping < cold - ctx * rd / 1e6, keepwarm='ON' if os.environ.get('TZ_KEEPWARM') == '1' else 'OFF')


def main(a):
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest='c', required=True); q = s.add_parser('plan')
    q.add_argument('--minutes', type=float, required=True); q.add_argument('--ctx', type=int, required=True); q.add_argument('--model', default='opus-5-5')
    q.add_argument('--every', type=float, default=50); q.add_argument('--ttl', type=float, default=60); q.add_argument('--cap', type=int, default=4)
    x = p.parse_args(a); r = plan(x.minutes, x.ctx, x.model, x.every, x.ttl, x.cap)
    if r['pings'] == 0: print('idle %dm < ttl: cache stays warm, no pings needed' % x.minutes)
    else: print('%d ping(s) ~$%.2f vs cold rewrite ~$%.2f: %s%s' % (r['pings'], r['pings_cost_usd'], r['cold_rewrite_usd'], 'worth it' if r['worth_it'] else 'not worth it', '' if r['covered'] else ' (cap leaves a gap)'))
    print('estimates only (list prices, API-equivalent); keepwarm %s: nothing is sent by this script' % r['keepwarm'])


if __name__ == '__main__': main(sys.argv[1:])
