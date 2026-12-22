"""Sound for the edit: one finished mix of sound effects (there is no music).

The cue sheet and the mixer live in tools/mix_sfx.py, which writes the file used here.
"""
import os

from . import config as C


def add_to_sequencer(sc, channel=1):
    sed = sc.sequence_editor or sc.sequence_editor_create()
    if not os.path.exists(C.MIX):
        raise FileNotFoundError(f"{C.MIX} is missing: run tools/mix_sfx.py first")
    s = sed.strips.new_sound("SFX_MIX", C.MIX, channel, 1)
    s.frame_final_end = C.TOTAL_FRAMES + 1
    return s
