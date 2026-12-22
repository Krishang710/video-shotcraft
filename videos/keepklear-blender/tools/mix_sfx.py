"""Mix the ad's sound track (sound effects only, no music) to assets/audio/mix.wav.

    python tools/mix_sfx.py "<project files>/SFX"

`CUES` are spotted on GLOBAL frames (1-900). `at="peak"` puts the loudest moment
of the sound on that frame (hits, whooshes, risers); `at="start"` its beginning.
Client files come from the project's SFX folder; names starting with "kk:" are
the small foley sounds made by tools/make_sfx.py. Needs ffmpeg and numpy.
"""
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR, FPS, FRAMES = 48000, 30, 900

# (frame, sound, gain dB, options)
CUES = [
    # S01 hospital: he walks in, camera rushes to the hand
    (10, "airy woosh", -17, {}),
    *[(f, "kk:step", -21 + (i % 2), dict(at="start", pan=0.1 if i % 2 else -0.1)) for i, f in enumerate((13, 27, 41, 56, 72, 88))],
    (97, "unique woosh", -10, {}),
    (99, "metallic hit", -13, {}),
    # S02 macro
    (121, "deep bass", -7, {}),
    *[(f, "pop up", -17 - i % 3, dict(rate=r, pan=p)) for i, (f, r, p) in enumerate((
        (131, 1.0, -.3), (136, 1.25, .3), (141, .85, .5), (146, 1.4, -.5), (151, 1.1, .4), (156, .95, -.2)))],
    *[(f, "ui pop", -12, dict(rate=r, pan=p)) for f, r, p in ((169, 1.2, -.2), (173, 1.5, .2), (177, 1.0, 0), (181, 1.35, .3))],
    (190, "soft sci-fi woosh", -16, {}),
    (224, "dark riser", -10, dict(max_lead=2.6)),
    # S03 sick at night
    (227, "suspense thud", -11, {}),
    (232, "clock ticking", -19, dict(at="start", length=2.6, fade=0.4)),
    *[(f, "kk:heartbeat", -13, dict(at="start")) for f in (240, 268)],
    (282, "kk:cough", -11, dict(at="start")),
    (329, "mind riser", -5, dict(max_lead=1.5)),
    (331, "flash", -10, {}),
    # S04 question and reveal
    *[(f + 2, "low digital click", -12, dict(rate=r)) for f, r in ((334, 1.0), (339, 1.06), (344, 1.12), (349, 1.19))],
    (358, "pop up", -10, {}), (363, "pop up", -8, dict(rate=0.8)),
    (384, "short woosh", -7, {}),
    (389, "energy burst", -8, {}),
    (392, "cinematic boom", -7, dict(length=3.0, fade=1.5)),
    (418, "ethereal riser", -21, dict(max_lead=1.0, length=2.2, fade=1.2)),
    (428, "sword sling", -14, {}),
    *[(f, "ui pop", -12, dict(rate=r)) for f, r in ((429, 1.0), (433, 1.12), (437, 1.26))],
    (463, "wind gust woosh", -9, dict(max_lead=0.35, length=1.0, fade=0.5)),
    # S05 pour, wipe, countdown
    *[(f, "kk:plip", -14 - i % 2 * 2, dict(rate=0.9 + 0.07 * (i % 4))) for i, f in enumerate(range(480, 495, 2))],
    (501, "airy woosh", -16, {}),
    *[(f, "kk:wipe", -14, dict(at="start", rate=r)) for f, r in ((500, 1.0), (513, 1.1), (526, 0.95), (538, 1.05))],
    (556, "soft sci-fi woosh", -14, {}),
    (565, "pop up", -9, {}),
    (568, "clock ticking", -9, dict(at="start", length=0.75, rate=1.9, fade=0.05)),
    (589, "high digital click", -8, {}),
    (591, "kk:ready", -9, dict(at="start")),
    # S06 sneeze (client's own sneeze recording: the 'choo' lands on frame 640)
    (640.5, "videoplayback", -1, {}),
    (641, "deep bass", -9, {}),
    (647, "slo-motion", -18, dict(length=1.4, fade=0.7)),
    *[(f, "kk:plip", -13, dict(rate=r, pan=p)) for f, r, p in ((662, 1.0, -.3), (665, 1.2, .2), (668, .9, 0), (671, 1.1, .4),
                                                               (674, 1.3, -.1))],
    (689, "deep woosh", -10, dict(max_lead=0.9, length=1.6, fade=0.6)),
    # S07 science
    (712, "kk:plip", -7, dict(rate=0.7)),
    (729, "charge", -13, dict(at="start", length=1.2, fade=0.5)),
    *[(738 + 4 * i, "ui pop", -8, dict(rate=0.9 + 0.09 * i, pan=-0.4 + 0.16 * i)) for i in range(6)],
    *[(739 + 4 * i, "kk:zap", -20, dict(rate=1 + 0.05 * i)) for i in range(6)],
    (766, "short digital click", -12, {}),
    (806, "airy woosh", -9, {}),
    # S08 finale
    (817, "impact transition", -9, dict(max_lead=0.35, length=2.6, fade=1.4)),
    (834, "sword sling", -16, {}),
    (833, "cinematic boom", -9, dict(length=2.2, fade=1.4)),
    *[(f, "ui pop", -13, dict(rate=r)) for f, r in ((838, 1.0), (842, 1.12), (850, 1.26))],
    (858, "kk:chime", -13, dict(at="start")),
]


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def step_sound(rng=np.random.default_rng(4)):
    """Soft shoe on a polished floor."""
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    noise = np.convolve(rng.standard_normal(n), np.ones(24) / 24, "same")
    x = 0.9 * np.sin(2 * np.pi * 95 * t * np.exp(-t * 6)) * np.exp(-t * 42) + 1.4 * noise * np.exp(-t * 60)
    return np.stack([x, x], 1).astype(np.float32)


def cough_sound(rng=np.random.default_rng(9)):
    """Two weak, muffled coughs: filtered noise over a falling voiced tone."""
    out = np.zeros((int(0.75 * SR), 2), np.float32)
    for at, amp, dur in ((0.0, 1.0, 0.20), (0.27, 0.75, 0.24)):
        n = int(dur * SR)
        t = np.arange(n) / SR
        env = np.minimum(1, t / 0.008) * np.exp(-t * 15)
        noise = rng.standard_normal(n)
        spec = np.fft.rfft(noise)
        f = np.fft.rfftfreq(n, 1 / SR)
        shape = sum(g * np.exp(-((f - c) / w) ** 2) for c, w, g in ((620, 220, 1.0), (1250, 330, 0.7), (2600, 600, 0.28)))
        breath = np.fft.irfft(spec * shape, n)
        breath /= np.abs(breath).max()
        ph = 2 * np.pi * np.cumsum(185 - 260 * t) / SR
        voice = sum(np.sin(ph * k) / k for k in (1, 2, 3, 4)) * 0.30
        i = int(at * SR)
        out[i:i + n] += (amp * env * (breath + voice))[:, None]
    return out


def find(folder):
    lib = {}
    for d, _s, fs in os.walk(folder):
        for f in fs:
            lib.setdefault(os.path.splitext(f)[0].lower(), os.path.join(d, f))
    return lib


def main(folder):
    lib, cache = find(folder), {}
    mix = np.zeros((FRAMES * SR // FPS + SR * 4, 2), np.float32)
    for frame, name, gain, o in CUES:
        if name not in cache:
            if name == "kk:step":
                x = step_sound()
            elif name == "kk:cough":
                x = cough_sound()
            elif name.startswith("kk:"):
                x = decode(os.path.join(ROOT, "assets", "audio", "sfx", name[3:] + ".wav"))
            else:
                x = decode(lib[name])
            cache[name] = x / max(1e-6, np.abs(x).max())
        x = cache[name]
        rate = o.get("rate", 1.0)
        if rate != 1.0:
            idx = np.arange(0, len(x) - 1, rate)
            x = np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1).astype(np.float32)
        env = np.abs(x).max(1)
        lead = int(env.argmax()) if o.get("at", "peak") == "peak" else int((env > 0.04).argmax())
        cut = max(0, lead - int(o["max_lead"] * SR)) if "max_lead" in o else (lead if o.get("at") == "start" else 0)
        x, lead = x[cut:].copy(), lead - cut
        if "length" in o:
            x = x[:lead + int(o["length"] * SR)]
        fi = min(len(x), int((0.25 if cut and o.get("at", "peak") == "peak" else 0.003) * SR))
        fo = min(len(x), int(o.get("fade", 0.02) * SR))
        x[:fi] *= np.linspace(0, 1, fi)[:, None]
        x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 2
        pan = o.get("pan", 0.0)
        x *= 10 ** (gain / 20) * np.array([min(1, 1 - pan), min(1, 1 + pan)], np.float32)
        s = int((frame - 1) / FPS * SR) - lead
        if s < 0:
            x, s = x[-s:], 0
        e = min(len(mix), s + len(x))
        mix[s:e] += x[:e - s]
    mix = mix[: FRAMES * SR // FPS]
    mix[-int(0.35 * SR):] *= np.linspace(1, 0, int(0.35 * SR))[:, None]
    raw = os.path.join(ROOT, "renders", "mix_raw.f32")
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    mix.astype("<f4").tofile(raw)
    out = os.path.join(ROOT, "assets", "audio", "mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", raw, "-af",
                    "loudnorm=I=-15:TP=-1.5:LRA=14,aresample=48000,apad,atrim=end_sample=" + str(FRAMES * SR // FPS), "-c:a", "pcm_s16le",
                    out], check=True)
    os.remove(raw)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1])
