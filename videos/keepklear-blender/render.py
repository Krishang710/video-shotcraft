"""Render the spot.

    blender -b keepklear_ad.blend -P render.py -- frames          # every shot -> PNG frames
    blender -b keepklear_ad.blend -P render.py -- frames S05_Application
    blender -b keepklear_ad.blend -P render.py -- assemble        # frames + audio -> MP4
    blender -b keepklear_ad.blend -P render.py -- preview         # 50% res, 8 samples, straight to MP4

`frames` is resumable and can run on several machines at once (existing
frames are skipped, placeholders reserve frames being rendered).
Output: renders/frames/<SHOT>/####.png and renders/KeepKlear_30s.mp4
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from kk import config as C, audio  # noqa: E402
import build  # noqa: E402


def render_frames(only=None):
    for name, _mod, _len in C.SHOTS:
        if only and name not in only:
            continue
        sc = bpy.data.scenes[name]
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
        r.use_placeholder = True
        print(f"[kk] rendering {name} -> {out}")
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(animation=True, scene=sc.name)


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
            print(f"[kk] WARNING {name}: {len(files)}/{length} frames rendered")
        if not files:
            continue
        s = strips.new_image(name, os.path.join(folder, files[0]), 5, offsets[name], fit_method="FIT")
        for f in files[1:length]:
            s.elements.append(f)
    audio.add_to_sequencer(fin, channel_music=1, channel_sfx=6)
    build.set_video_output(fin, output or os.path.join(C.RENDERS, "KeepKlear_30s.mp4"))
    with bpy.context.temp_override(scene=fin):
        bpy.ops.render.render(animation=True, scene=fin.name)
    print("[kk] wrote", fin.render.filepath)


def preview():
    """Quick look at the whole spot: renders the EDIT scene's live strips."""
    ed = bpy.data.scenes["EDIT"]
    for name, _m, _l in C.SHOTS:
        sc = bpy.data.scenes[name]
        sc.render.resolution_percentage = 50
        sc.eevee.taa_render_samples = 8
    ed.render.resolution_percentage = 50
    build.set_video_output(ed, os.path.join(C.RENDERS, "KeepKlear_30s_preview.mp4"))
    with bpy.context.temp_override(scene=ed):
        bpy.ops.render.render(animation=True, scene=ed.name)
    print("[kk] wrote", ed.render.filepath)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["frames"]
    cmd, rest = argv[0], argv[1:]
    if cmd == "frames":
        render_frames(rest or None)
    elif cmd == "assemble":
        assemble()
    elif cmd == "preview":
        preview()
    else:
        raise SystemExit("usage: render.py -- frames [SHOT ...] | assemble | preview")
