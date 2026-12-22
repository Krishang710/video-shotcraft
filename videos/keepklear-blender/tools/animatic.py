"""Low-res motion check: every Nth frame of the chosen shots.

    blender -b -P tools/animatic.py -- 3 s01_hospital s02_contamination
    python tools/animatic.py join 3        # frames + mix.wav -> renders/animatic.mp4 (needs ffmpeg)

Env: KK_RES_PERCENT (default 33), KK_STILL_SAMPLES (default 6), KK_DRAFT=1 (no
cast shadows or reflections: about ten times faster without a graphics card).
"""
import importlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("KK_RES_PERCENT", "33")
OUT = os.path.join(ROOT, "renders", "animatic")

if "join" in sys.argv:
    step = int(sys.argv[sys.argv.index("join") + 1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", f"30/{step}", "-pattern_type", "glob", "-i",
                    os.path.join(OUT, "*.png"), "-i", os.path.join(ROOT, "assets", "audio", "mix.wav"), "-t", "30",
                    "-vf", "fps=30,scale=1280:-2:flags=lanczos", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "256k", os.path.join(ROOT, "renders", "animatic.mp4")], check=True)
    raise SystemExit

import bpy  # noqa: E402
from kk import config as C, style  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
step, mods = int(args[0]), args[1:]
os.makedirs(OUT, exist_ok=True)
offsets = C.shot_offsets()
for name, mod_name, length in C.SHOTS:
    if mod_name not in mods:
        continue
    sc = style.finish(importlib.import_module("shots." + mod_name).build())
    sc.eevee.taa_render_samples = int(os.environ.get("KK_STILL_SAMPLES", "6"))
    if os.environ.get("KK_DRAFT"):
        sc.eevee.use_shadows = sc.eevee.use_raytracing = False
    for f in range(1, length + 1):
        g = offsets[name] + f - 1
        if (g - 1) % step:
            continue
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f"{g:04d}.png")
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True, scene=sc.name)
