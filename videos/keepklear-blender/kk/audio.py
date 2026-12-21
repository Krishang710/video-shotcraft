"""Music + sound-effect spotting for the 30 s edit.

Cue frames are GLOBAL (1-900). Shot start frames:
  S01 1 | S02 121 | S03 226 | S04 331 | S05 466 | S06 601 | S07 691 | S08 811
"""
import os

import bpy

from . import config as C
from .util import key

# (global frame, sfx file, volume)
CUES = [
    # S01 hospital
    (84, "whoosh", 0.55),             # push-in to the hand
    (118, "riser", 0.35),
    # S02 macro
    (121, "boom", 0.8),               # match cut: we drop to microscopic scale
    (125, "bloop", 0.5), (131, "bloop", 0.45), (137, "pop", 0.4), (143, "bloop", 0.45), (149, "pop", 0.35),
    (172, "plip", 0.5), (176, "plip", 0.45), (180, "plip", 0.5),   # germs jump onto skin
    (198, "whoosh_long", 0.5),        # dive into the germ
    # S03 sick
    (226, "heartbeat", 0.6), (254, "heartbeat", 0.5), (283, "heartbeat", 0.45),
    (309, "riser", 0.5),              # push into the lamp light
    # S04 question + reveal
    (334, "tick", 0.35), (339, "tick", 0.35), (344, "tick", 0.35), (349, "tick", 0.35),
    (356, "pop", 0.4), (361, "pop", 0.45),
    (380, "whoosh", 0.7),             # words blast away
    (388, "boom", 0.7), (389, "shimmer", 0.6),   # bottle spins up
    (426, "chime", 0.45),             # lock-up
    (456, "whip", 0.8),               # whip pan out
    # S05 application
    (466, "whip", 0.6),
    (474, "spray", 0.7),
    (486, "wipe", 0.55),
    (500, "shimmer", 0.35),
    (556, "pop", 0.4),                # timer pops on
    (562, "tick", 0.4), (568, "tick", 0.4), (574, "tick", 0.4), (580, "tick", 0.4),
    (588, "ready", 0.6),
    # S06 sneeze
    (621, "inhale", 0.6),
    (640, "sneeze", 0.9),
    (658, "plip", 0.5), (662, "plip", 0.45), (665, "plip", 0.5), (669, "plip", 0.4),
    (664, "zap", 0.35),
    (672, "whoosh", 0.5),             # push into the surface
    # S07 science
    (691, "whoosh", 0.4),
    (712, "plip", 0.6),               # droplet lands
    (729, "zap", 0.5),
    (738, "pop", 0.5), (742, "pop", 0.5), (746, "pop", 0.5), (750, "pop", 0.5), (754, "pop", 0.5), (758, "pop", 0.5),
    (790, "whoosh_long", 0.5),        # iris
    # S08 finale
    (812, "whoosh", 0.5),
    (832, "logo_sting", 0.8),
    (833, "boom", 0.45),
]

# Music volume automation: tense and low under the problem, opens up at the reveal.
MUSIC_VOLUME = [(1, 0.0), (8, 0.32), (300, 0.32), (331, 0.18), (386, 0.85), (830, 0.7), (880, 0.6), (900, 0.0)]


def add_to_sequencer(sc, channel_music=1, channel_sfx=2):
    sed = sc.sequence_editor or sc.sequence_editor_create()
    strips = sed.strips if hasattr(sed, "strips") else sed.sequences
    if os.path.exists(C.MUSIC):
        m = strips.new_sound("MUSIC", C.MUSIC, channel_music, 1)
        m.frame_final_end = C.TOTAL_FRAMES + 1
        for f, v in MUSIC_VOLUME:
            key(m, "volume", f, v)
    else:
        print("[kk] music not found:", C.MUSIC)
    used = {}
    for f, name, vol in CUES:
        path = os.path.join(C.SFX_DIR, name + ".wav")
        if not os.path.exists(path):
            print("[kk] missing sfx", path)
            continue
        # stack overlapping cues on separate channels
        ch = channel_sfx
        while any(a <= f < b for a, b in used.get(ch, [])):
            ch += 1
        s = strips.new_sound(f"SFX_{f:03d}_{name}", path, ch, f)
        s.volume = vol
        used.setdefault(ch, []).append((f, s.frame_final_end))
    return sed
