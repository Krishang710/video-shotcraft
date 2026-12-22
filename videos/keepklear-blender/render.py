"""Render the spot.

    blender -b -P render.py -- film                    # everything: all frames, then the MP4
    blender -b -P render.py -- frames S05_Application   # only some shots (default: all) -> PNG frames
    blender -b -P render.py -- assemble                 # frames + sound mix -> MP4

Scenes are built from the scripts, no .blend needed. Rendering is resumable:
frames already on disk are skipped, so delete a shot's folder to redo it.
Output: renders/frames/<SHOT>/####.png and renders/KeepKlear_30s.mp4
"""
import importlib
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from kk import config as C, audio, style  # noqa: E402
import build  # noqa: E402


def render_frames(only=None):
    for name, mod, _len in C.SHOTS:
        if only and name not in only:
            continue
        sc = bpy.data.scenes.get(name) or style.finish(importlib.import_module("shots." + mod).build())
        out = os.path.join(C.RENDERS, "frames", name)
        os.makedirs(out, exist_ok=True)
        r = sc.render
        if hasattr(r.image_settings, "media_type"):
            r.image_settings.media_type = "IMAGE"
        r.image_settings.file_format = "PNG"
        r.image_settings.color_mode = "RGB"
        r.image_settings.compression = 15
        r.filepath = os.path.join(out, "")
        r.use_overwrite = False
        r.use_placeholder = False
        print(f"[kk] rendering {name} -> {out}", flush=True)
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(animation=True, scene=sc.name)


def missing(name, length):
    folder = os.path.join(C.RENDERS, "frames", name)
    return [f for f in range(1, length + 1) if not os.path.isfile(os.path.join(folder, f"{f:04d}.png"))]


def film():
    """The whole job: one background Blender per shot (keeps memory low), then the MP4."""
    gentle = {"creationflags": subprocess.BELOW_NORMAL_PRIORITY_CLASS} if os.name == "nt" else {}
    for name, _mod, length in C.SHOTS:
        for _attempt in range(3):          # frames already on disk are skipped, so a retry resumes
            if not missing(name, length):
                break
            t0 = time.time()
            subprocess.run([bpy.app.binary_path or sys.executable, "-b", "-P", os.path.abspath(__file__), "--", "frames", name],
                           **gentle)
            print(f"[kk] {name}: {length - len(missing(name, length))}/{length} frames, {time.time() - t0:.0f} s", flush=True)
        if missing(name, length):
            raise SystemExit(f"[kk] {name} is incomplete, frames missing: {missing(name, length)[:10]}")
    assemble()


def assemble(output=None):
    """Image-sequence strips (from `frames`) + audio -> MP4."""
    if "FINAL" in bpy.data.scenes:
        bpy.data.scenes.remove(bpy.data.scenes["FINAL"])
    fin = bpy.data.scenes.new("FINAL")
    r = fin.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = C.RES_X, C.RES_Y, 100
    r.fps, r.fps_base = C.FPS, 1.0
    fin.frame_start, fin.frame_end = 1, C.TOTAL_FRAMES
    fin.view_settings.view_transform = "Standard"
    sed = fin.sequence_editor_create()
    strips = sed.strips if hasattr(sed, "strips") else sed.sequences
    offsets = C.shot_offsets()
    for name, _mod, length in C.SHOTS:
        folder = os.path.join(C.RENDERS, "frames", name)
        files = sorted(f for f in os.listdir(folder) if f.endswith(".png")) if os.path.isdir(folder) else []
        if len(files) < length:
            raise SystemExit(f"[kk] {name}: only {len(files)}/{length} frames rendered")
        s = strips.new_image(name, os.path.join(folder, files[0]), 5, offsets[name], fit_method="FIT")
        for f in files[1:length]:
            s.elements.append(f)
    audio.add_to_sequencer(fin)
    build.set_video_output(fin, output or os.path.join(C.RENDERS, "KeepKlear_30s.mp4"))
    with bpy.context.temp_override(scene=fin):
        bpy.ops.render.render(animation=True, scene=fin.name)
    print("[kk] wrote", fin.render.filepath)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["film"]
    cmd, rest = argv[0], argv[1:]
    if cmd == "film":
        film()
    elif cmd == "frames":
        render_frames(rest or None)
    elif cmd == "assemble":
        assemble()
    else:
        raise SystemExit("usage: render.py -- film | frames [SHOT ...] | assemble")
