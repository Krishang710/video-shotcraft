"""Synthesise the spot's sound effects (no licensing strings attached).

    python tools/make_sfx.py          # needs numpy

Writes 48 kHz mono WAVs to assets/audio/sfx/. These are designed, clean
placeholders that already sit in the right places in the edit (see
kk/audio.py). Swap any file for a library sound with the same name, e.g.
a real sneeze recording for sneeze.wav.
"""
import os
import wave

import numpy as np

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "audio", "sfx")
rng = np.random.default_rng(7)


def t(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, r=0.2, curve=4.0):
    e = np.ones(n)
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    tail = np.linspace(0, 1, n - na)
    e[na:] = (1 - tail) ** curve if r else 1
    return e


def lowpass(x, cutoff):
    """One-pole low-pass; cutoff may be an array (sweeps)."""
    cutoff = np.broadcast_to(cutoff, x.shape)
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def save(name, x):
    os.makedirs(OUT, exist_ok=True)
    x = np.clip(x, -1, 1)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    print("wrote", name)


def whoosh(d=0.6, f0=300, f1=4000, peak_at=0.6):
    n = int(SR * d)
    noise = rng.standard_normal(n)
    sweep = np.geomspace(f0, f1, n)
    x = lowpass(noise, sweep) - lowpass(noise, sweep * 0.25)
    shape = np.sin(np.pi * np.clip(np.linspace(0, 1, n) / peak_at, 0, 1) / 2) ** 2
    shape *= np.where(np.linspace(0, 1, n) > peak_at, (1 - (np.linspace(0, 1, n) - peak_at) / (1 - peak_at)) ** 2, 1)
    return norm(x * shape, 0.8)


def boom(d=1.2, f=48):
    tt = t(d)
    pitch = f * (1 + 1.5 * np.exp(-tt * 18))
    x = np.sin(2 * np.pi * np.cumsum(pitch) / SR) * np.exp(-tt * 3.5)
    click = lowpass(rng.standard_normal(len(tt)), 2500) * np.exp(-tt * 60) * 0.6
    return norm(x + click, 0.9)


def pop(d=0.18, f0=900, f1=300):
    tt = t(d)
    pitch = np.geomspace(f0, f1, len(tt))
    x = np.sin(2 * np.pi * np.cumsum(pitch) / SR) * env(len(tt), 0.002, 1, 3)
    return norm(x, 0.7)


def bloop(d=0.22):
    tt = t(d)
    pitch = 220 + 500 * tt / d
    x = np.sin(2 * np.pi * np.cumsum(pitch) / SR) * np.sin(np.pi * tt / d) ** 2
    return norm(x, 0.6)


def chime(freqs=(1318.5, 1760, 2637), d=1.6):
    tt = t(d)
    x = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * (2.5 + i)) for i, f in enumerate(freqs))
    x += 0.3 * np.sin(2 * np.pi * freqs[0] * 2.01 * tt) * np.exp(-tt * 6)
    return norm(x * env(len(tt), 0.003, 1, 1.5), 0.6)


def shimmer(d=1.4):
    tt = t(d)
    x = np.zeros_like(tt)
    for k in range(28):
        st = rng.uniform(0, d * 0.7)
        f = rng.choice([1568, 2093, 2349, 2637, 3136, 3520])
        seg = tt >= st
        tl = tt[seg] - st
        x[seg] += np.sin(2 * np.pi * f * tl) * np.exp(-tl * 9) * rng.uniform(0.3, 1)
    return norm(x * np.sin(np.pi * tt / d) ** 0.5, 0.5)


def tick(d=0.05):
    tt = t(d)
    x = highpass(rng.standard_normal(len(tt)), 3000) * np.exp(-tt * 140)
    x += np.sin(2 * np.pi * 3200 * tt) * np.exp(-tt * 90) * 0.5
    return norm(x, 0.5)


def spray(d=0.55):
    n = int(SR * d)
    x = highpass(rng.standard_normal(n), 3500)
    e = np.ones(n)
    e[:int(0.02 * SR)] = np.linspace(0, 1, int(0.02 * SR))
    e[-int(0.15 * SR):] = np.linspace(1, 0, int(0.15 * SR)) ** 2
    return norm(x * e, 0.55)


def wipe(d=2.2, strokes=8):
    n = int(SR * d)
    tt = np.linspace(0, d, n)
    x = lowpass(rng.standard_normal(n), 2200) - lowpass(rng.standard_normal(n), 300) * 0.2
    am = 0.35 + 0.65 * np.abs(np.sin(np.pi * strokes * tt / d))
    return norm(x * am * env(n, 0.05, 1, 0.5), 0.45)


def inhale(d=0.6):
    n = int(SR * d)
    x = lowpass(rng.standard_normal(n), np.geomspace(600, 2200, n))
    return norm(x * np.linspace(0, 1, n) ** 1.5, 0.35)


def sneeze(d=0.5):
    # 'ah-' (breathy formant) + '-CHOO' (noise burst): a placeholder only
    n = int(SR * d)
    tt = t(d)
    burst = highpass(rng.standard_normal(n), 1200) * np.exp(-tt * 9)
    vowel = (np.sin(2 * np.pi * 180 * tt) + 0.5 * np.sin(2 * np.pi * 360 * tt)) * np.exp(-tt * 12) * 0.5
    x = burst + lowpass(vowel, 1500)
    x[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))
    return norm(x, 0.8)


def plip(d=0.08):
    tt = t(d)
    x = np.sin(2 * np.pi * np.geomspace(2400, 1200, len(tt)) * tt) * np.exp(-tt * 70)
    return norm(x, 0.4)


def zap(d=0.35):
    tt = t(d)
    x = np.sign(np.sin(2 * np.pi * (600 + 1800 * tt / d) * tt)) * 0.3 + np.sin(2 * np.pi * 1200 * tt) * 0.4
    return norm(lowpass(x, 5000) * np.exp(-tt * 9), 0.45)


def heartbeat(d=0.9):
    tt = t(d)
    def thump(st, a):
        seg = tt >= st
        tl = tt[seg] - st
        y = np.zeros_like(tt)
        y[seg] = np.sin(2 * np.pi * 55 * tl) * np.exp(-tl * 22) * a
        return y
    return norm(thump(0.0, 1.0) + thump(0.22, 0.7), 0.8)


def riser(d=1.2):
    n = int(SR * d)
    x = lowpass(rng.standard_normal(n), np.geomspace(200, 7000, n))
    tone = np.sin(2 * np.pi * np.cumsum(np.geomspace(200, 900, n)) / SR) * 0.3
    return norm((x + tone) * np.linspace(0, 1, n) ** 2, 0.6)


if __name__ == "__main__":
    save("whoosh", whoosh())
    save("whoosh_long", whoosh(0.9, 200, 6000, 0.7))
    save("whip", whoosh(0.3, 600, 8000, 0.5))
    save("boom", boom())
    save("pop", pop())
    save("bloop", bloop())
    save("chime", chime())
    save("ready", chime((1046.5, 1568, 2093), 1.0))
    save("logo_sting", chime((784, 1174.7, 1568, 2349.3), 2.2))
    save("shimmer", shimmer())
    save("tick", tick())
    save("spray", spray())
    save("wipe", wipe())
    save("inhale", inhale())
    save("sneeze", sneeze())
    save("plip", plip())
    save("zap", zap())
    save("heartbeat", heartbeat())
    save("riser", riser())
