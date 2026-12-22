"""Render check stills of one or more shots.

    blender -b -P tools/stills.py -- s01_hospital s02_contamination
    blender -b -P tools/stills.py -- s05_application 40 60 80     # chosen frames
    blender -b -P tools/stills.py -- all

Writes renders/stills/<scene>_f###.png (each shot's STILLS frames by default).
Env: KK_RES_PERCENT (default 25), KK_STILL_SAMPLES (default 8).
"""
import importlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("KK_RES_PERCENT", "25")

import bpy  # noqa: E402
from kk import config as C, style  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
frames = [int(a) for a in args if a.isdigit()]
mods = [a for a in args if not a.isdigit()]
if mods == ["all"]:
    mods = [m for _n, m, _l in C.SHOTS]
out_dir = os.path.join(C.RENDERS, "stills")
os.makedirs(out_dir, exist_ok=True)

for mod_name in mods:
    mod = importlib.import_module("shots." + mod_name)
    sc = style.finish(mod.build())
    sc.eevee.taa_render_samples = int(os.environ.get("KK_STILL_SAMPLES", "8"))
    if os.environ.get("KK_DRAFT"):          # quick pose check: no cast shadows or reflections
        sc.eevee.use_shadows = sc.eevee.use_raytracing = False
    for f in frames or mod.STILLS:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out_dir, f"{sc.name}_f{f:03d}.png")
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True, scene=sc.name)
        print("STILL", sc.render.filepath, flush=True)
