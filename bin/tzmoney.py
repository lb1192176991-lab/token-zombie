#!/usr/bin/env python3
"""Money split of a chat: cached vs uncached input, with and without caching. Uses tzprice (EST list prices, never billing data).
Usage: tzmoney.py [transcript.jsonl] [--json]   (default: newest transcript under ~/.claude/projects)
Library: split(model, input, cache_read, cache_write_5m, cache_write_1h, output) -> dict."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tzprice

def split(model, inp, cr, cw5=0, cw1=0, out=0):
    pin, pout = tzprice.price(model); C = tzprice.CACHE
    d = dict(uncached_input=inp * pin / 1e6, cache_read=cr * C['read'] * pin / 1e6,
             cache_write=(cw5 * C['write_5m'] + cw1 * C['write_1h']) * pin / 1e6, output=out * pout / 1e6)
    d['total'] = sum(d.values())
    d['without_cache'] = ((inp + cr + cw5 + cw1) * pin + out * pout) / 1e6
    d['saved'] = d['without_cache'] - d['total']
    return d

def scan(path):
    t = dict(inp=0, cr=0, cw5=0, cw1=0, out=0); model = None; ids = set()
    for l in open(path, errors='ignore', encoding='utf-8'):
        try: d = json.loads(l)
        except ValueError: continue
        m = d.get('message')
        if not isinstance(m, dict) or not m.get('usage'): continue
        if m.get('id') in ids: continue  # one API reply is logged once per content block
        ids.add(m.get('id')); u = m['usage']; model = m.get('model') or model
        cc = u.get('cache_creation') or {}
        w1 = cc.get('ephemeral_1h_input_tokens', 0); w5 = cc.get('ephemeral_5m_input_tokens', u.get('cache_creation_input_tokens', 0) - w1)
        t['inp'] += u.get('input_tokens', 0); t['cr'] += u.get('cache_read_input_tokens', 0)
        t['cw5'] += w5; t['cw1'] += w1; t['out'] += u.get('output_tokens', 0)
    return model, t

def main(a):
    f = next((x for x in a if not x.startswith('--')), None) or max(glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')), key=os.path.getmtime)
    model, t = scan(f); d = split(model, t['inp'], t['cr'], t['cw5'], t['cw1'], t['out'])
    if '--json' in a: print(json.dumps(d)); return
    print('cost [%s, priced as %s]: total $%.2f = uncached input $%.2f + cache reads $%.2f + cache writes $%.2f + output $%.2f'
          % (tzprice.LABEL, tzprice.family(model), d['total'], d['uncached_input'], d['cache_read'], d['cache_write'], d['output']))
    print('without caching the same chat would cost ~$%.2f (caching saved ~$%.2f)' % (d['without_cache'], d['saved']))

if __name__ == '__main__': main(sys.argv[1:])
