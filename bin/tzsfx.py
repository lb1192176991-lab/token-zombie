#!/usr/bin/env python3
"""Generate the Mod's mode-switch sound effects (assets/sounds/mode-*.wav). Deterministic; stdlib only.
Usage: python3 bin/tzsfx.py [out_dir]   (default: <repo>/assets/sounds)"""
import tzutf8  # noqa: F401  Windows: UTF-8 stdio, not the code page (no-op elsewhere)
import math, os, struct, sys, wave

RATE = 22050
# per mode: list of (freq Hz, seconds); off falls, lite one blip, full rises, ultra rises fast to a high note
NOTES = {
    'off': [(660, .08), (440, .08), (294, .14)],
    'lite': [(784, .12)],
    'full': [(523, .08), (784, .14)],
    'ultra': [(523, .06), (659, .06), (784, .06), (1047, .16)],
}


def tone(f, s, gain=.35):
    n = int(RATE * s)
    out = []
    for i in range(n):
        env = min(1, i / 200) * min(1, (n - i) / (n * .6))  # short attack, soft tail: no clicks
        # square-ish zombie buzz: sine + a little 3rd harmonic
        v = math.sin(2 * math.pi * f * i / RATE) + .25 * math.sin(6 * math.pi * f * i / RATE)
        out.append(int(32767 * gain * env * v / 1.25))
    return out


def _bp(x, f0, q):
    """Resonant band-pass (RBJ biquad), one formant."""
    w = 2 * math.pi * f0 / RATE
    al = math.sin(w) / (2 * q)
    b0, b2, a0, a1, a2 = al, -al, 1 + al, -2 * math.cos(w), 1 - al
    x1 = x2 = y1 = y2 = 0.0
    out = []
    for v in x:
        y = (b0 * v + b2 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1, y2, y1 = x1, v, y1, y
        out.append(y)
    return out


def groan():
    """Zombie groan for a mascot click: ~1.7 s rotting 'uuuhh-aaarrgh'. Buzzy glottal source (jittery, with a sub-octave for vocal fry)
    sliding 120 -> 52 Hz, two moving vowel formants, ragged amplitude, breathy rasp, soft clipping. Deterministic, stdlib only."""
    n, seed, ph, ph2 = int(RATE * 1.7), 777, 0.0, 0.0
    src, noise_l = [], []
    for i in range(n):
        t = i / RATE
        k = t / 1.7
        seed = (seed * 1103515245 + 12345) & 0x7fffffff
        r = seed / 0x7fffffff - .5
        f = 120 - 68 * k ** .8 + 5 * math.sin(2 * math.pi * 6.3 * t) + 9 * r  # falling pitch, wobble, jitter
        ph += 2 * math.pi * f / RATE
        ph2 += math.pi * f / RATE  # sub-octave = vocal fry
        saw = (ph / math.pi) % 2 - 1
        fry = (ph2 / math.pi) % 2 - 1
        src.append(saw + .7 * fry)
        noise_l.append(r)
    f1 = _bp(src, 480, 3.5)  # 'uh' vowel region, opened toward 'ah' by the mix below
    f2 = _bp(src, 820, 4.0)
    f3 = _bp(src, 1450, 5.0)
    rasp = _bp(noise_l, 2600, 1.2)
    out = []
    for i in range(n):
        t = i / RATE
        k = t / 1.7
        env = min(1, i / 3000) * min(1, (n - i) / (n * .35)) * (.75 + .25 * math.sin(2 * math.pi * 4.1 * t + 3 * k))  # ragged
        open_ = k  # vowel opens as it falls
        v = (1.4 - open_) * f1[i] + (.5 + open_) * f2[i] + .35 * f3[i] + (.5 + .6 * k) * rasp[i]
        out.append(int(32767 * .85 * math.tanh(1.6 * env * v)))
    return out


def main(out):
    os.makedirs(out, exist_ok=True)
    for mode, notes in NOTES.items():
        pcm = [x for f, s in notes for x in tone(f, s)]
        with wave.open(os.path.join(out, f'mode-{mode}.wav'), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(struct.pack(f'<{len(pcm)}h', *pcm))
    pcm = groan()
    with wave.open(os.path.join(out, 'groan.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(struct.pack(f'<{len(pcm)}h', *pcm))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'sounds'))
