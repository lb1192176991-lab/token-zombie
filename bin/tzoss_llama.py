#!/usr/bin/env python3
"""Optional local-model helper for cheap bulk tasks (ggml-org/llama.cpp, MIT, third_party/llama.cpp). Free, offline, explicit call only; never auto-run.
Usage: tzoss_llama.py check | classify --labels a,b,c TEXT | summarize TEXT
Model: $TZ_LLAMA_MODEL (a .gguf path; ChatML models such as Qwen3). Binary: llama-completion on PATH."""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import os, re, shutil, subprocess, sys

BIN = 'llama-completion'


def run(prompt, n, grammar=None, model=None, timeout=120):
    model = model or os.environ.get('TZ_LLAMA_MODEL', '')
    if not shutil.which(BIN): raise SystemExit('%s not found (brew install llama.cpp)' % BIN)
    if not model.endswith('.gguf') or not os.path.isfile(model): raise SystemExit('set TZ_LLAMA_MODEL to an existing .gguf file')
    full = '<|im_start|>user\n%s /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n' % prompt
    cmd = [BIN, '-m', model, '-p', full, '-n', str(n), '--temp', '0', '-ngl', '99', '--no-display-prompt', '--log-disable']
    if grammar: cmd += ['--grammar', grammar]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return re.sub(r'<think>.*?</think>', '', r.stdout, flags=re.S).replace('> EOF by user', '').strip()


def classify(text, labels, **k):
    if not labels or any(not re.fullmatch(r'[\w -]+', l) for l in labels): raise SystemExit('labels must be plain words')
    g = 'root ::= ' + ' | '.join('"%s"' % l for l in labels)
    return run('Classify the text as one of: %s.\nText: %s\nAnswer with the label only.' % (', '.join(labels), text), 8, g, **k)


def main(a):
    if not a or a[0] not in ('check', 'classify', 'summarize'): raise SystemExit(__doc__)
    if a[0] == 'check':
        print(subprocess.run([BIN, '--version'], capture_output=True, text=True).stderr.strip().splitlines()[-2:] if shutil.which(BIN) else '%s missing' % BIN); return
    if a[0] == 'classify':
        if len(a) < 4 or a[1] != '--labels': raise SystemExit(__doc__)
        print(classify(' '.join(a[3:]), a[2].split(',')))
    else: print(run('Summarize in 2 short sentences:\n' + ' '.join(a[1:]), 120))


if __name__ == '__main__': main(sys.argv[1:])
