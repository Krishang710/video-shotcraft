"""Lay the rendered stills out as a storyboard sheet (needs Pillow).

    python tools/storyboard.py        # after tools/stills.py -> renders/storyboard.png
"""
import glob
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kk import config as C  # noqa: E402

STILLS = os.path.join(C.RENDERS, "stills")
font = ImageFont.truetype(C.FONT_BOLD, 22)
small = ImageFont.truetype(C.FONT_LIGHT, 18)
offsets = C.shot_offsets()

rows = []
for name, _mod, length in C.SHOTS:
    files = sorted(glob.glob(os.path.join(STILLS, f"{name}_f*.png")))
    if files:
        rows.append((name, length, files))
if not rows:
    raise SystemExit("no stills found, run tools/stills.py first")

tw, th = 400, 225
cols = max(len(f) for _n, _l, f in rows)
pad, head = 12, 34
W = pad + cols * (tw + pad) + 260
H = pad + len(rows) * (th + head + pad)
sheet = Image.new("RGB", (W, H), (245, 248, 250))
d = ImageDraw.Draw(sheet)
for r, (name, length, files) in enumerate(rows):
    y = pad + r * (th + head + pad)
    g0 = offsets[name]
    d.text((pad, y + 4), f"{name.replace('_', '  ')}", font=font, fill=(29, 35, 87))
    t0, t1 = (g0 - 1) / C.FPS, (g0 - 1 + length) / C.FPS
    d.text((pad + cols * (tw + pad), y + head + 8), f"{t0:.1f}-{t1:.1f} s\n{length} frames", font=small,
           fill=(97, 118, 127))
    for c, f in enumerate(files):
        im = Image.open(f).convert("RGB").resize((tw, th), Image.LANCZOS)
        x = pad + c * (tw + pad)
        sheet.paste(im, (x, y + head))
        fr = int(re.search(r"_f(\d+)", f).group(1))
        d.rectangle([x, y + head + th - 26, x + 150, y + head + th], fill=(29, 35, 87))
        d.text((x + 6, y + head + th - 24), f"f{fr}  ({(g0 + fr - 2) / C.FPS:.2f}s)", font=small, fill=(255, 255, 255))
out = os.path.join(C.RENDERS, "storyboard.png")
sheet.save(out)
print("wrote", out)
