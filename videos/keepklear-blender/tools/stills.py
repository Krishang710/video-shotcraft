"""Render storyboard stills of one or more shots (fast preview quality).

    blender -b -P tools/stills.py -- s01_hospital s02_contamination
    blender -b -P tools/stills.py -- all

Writes renders/stills/<scene>_f###.png using each shot's STILLS frames.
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
mods = [m for _n, m, _l in C.SHOTS] if args == ["all"] else args
out_dir = os.path.join(C.RENDERS, "stills" if style.STYLE == "clean" else f"stills_{style.STYLE}")
os.makedirs(out_dir, exist_ok=True)
samples = int(os.environ.get("KK_STILL_SAMPLES", "8"))

for mod_name in mods:
    mod = importlib.import_module("shots." + mod_name)
    sc = style.finish(mod.build())
    sc.eevee.taa_render_samples = samples
    for f in getattr(mod, "STILLS", [1]):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out_dir, f"{sc.name}_f{f:03d}.png")
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True, scene=sc.name)
        print("STILL", sc.render.filepath)
