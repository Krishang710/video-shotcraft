"""Build the whole Keep Klear spot into one .blend.

    blender -b -P build.py                 # all 8 shots + EDIT scene
    blender -b -P build.py -- s05_application   # rebuild only some shots

Creates keepklear_ad.blend next to this file with one scene per shot
(S01_Hospital ... S08_Finale) and an EDIT scene whose sequencer places the
shots back to back (900 frames, 30 fps) with the sound mix.
Open it in Blender, pick a scene from the top bar and press Space to play.
"""
import importlib
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from kk import config as C, audio, style, util as U  # noqa: E402

BLEND = os.path.join(ROOT, "keepklear_ad.blend")


def build_edit(scenes):
    """EDIT scene: shot scenes as strips (live, no pre-render needed) + audio."""
    if "EDIT" in bpy.data.scenes:
        bpy.data.scenes.remove(bpy.data.scenes["EDIT"])
    ed = bpy.data.scenes.new("EDIT")
    r = ed.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = C.RES_X, C.RES_Y, C.RES_PERCENT
    r.fps, r.fps_base = C.FPS, 1.0
    ed.frame_start, ed.frame_end = 1, C.TOTAL_FRAMES
    ed.view_settings.view_transform = "Standard"
    sed = ed.sequence_editor_create()
    strips = sed.strips if hasattr(sed, "strips") else sed.sequences
    offsets = C.shot_offsets()
    for name, _mod, length in C.SHOTS:
        sc = scenes.get(name) or bpy.data.scenes.get(name)
        if sc is None:
            continue
        s = strips.new_scene(name, sc, 5, offsets[name])
        s.frame_final_duration = length
    audio.add_to_sequencer(ed)
    set_video_output(ed, os.path.join(C.RENDERS, "KeepKlear_30s.mp4"))
    return ed


def set_video_output(sc, path):
    r = sc.render
    im = r.image_settings
    if hasattr(im, "media_type"):          # Blender 5.0+
        im.media_type = "VIDEO"
    im.file_format = "FFMPEG"
    r.ffmpeg.format = "MPEG4"
    r.ffmpeg.codec = "H264"
    r.ffmpeg.constant_rate_factor = "NONE"       # fixed bitrate instead of a quality target
    r.ffmpeg.video_bitrate = C.VIDEO_KBPS
    r.ffmpeg.minrate = 0
    r.ffmpeg.maxrate = C.VIDEO_KBPS * 5 // 4
    r.ffmpeg.buffersize = C.VIDEO_KBPS * 2
    r.ffmpeg.ffmpeg_preset = "BEST"
    r.ffmpeg.gopsize = C.FPS
    r.ffmpeg.audio_codec = "AAC"
    r.ffmpeg.audio_bitrate = 320
    r.ffmpeg.audio_mixrate = 48000
    r.ffmpeg.audio_channels = "STEREO"
    r.filepath = path


def main(only=None):
    scenes = {}
    for name, mod_name, _len in C.SHOTS:
        if only and mod_name not in only:
            continue
        print(f"[kk] building {name}")
        mod = importlib.import_module("shots." + mod_name)
        scenes[name] = style.finish(mod.build())
    build_edit(scenes)
    # drop Blender's default startup scene if present
    for sc in list(bpy.data.scenes):
        if sc.name == "Scene" and len(bpy.data.scenes) > 1:
            bpy.data.scenes.remove(sc)
    if bpy.context.window:
        bpy.context.window.scene = bpy.data.scenes["EDIT"]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[kk] saved", BLEND)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    main(argv or None)
