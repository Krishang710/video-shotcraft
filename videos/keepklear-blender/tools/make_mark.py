"""Redraw the Keep Klear mark sharp enough for 1080p close-ups.

    python tools/make_mark.py        # -> assets/brand/keepklear-mark.png (Pillow)

The supplied logo is a small JPEG, so its edges look soft on the end card. The
polygons are traced 1:1 from it (coordinates in the source pixels x 7).
"""
import os

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "brand", "keepklear-mark.png")
SIZE, SS, K = (952, 1134), 4, 2           # traced canvas, supersampling, output scale
CYAN, NAVY = (50, 170, 221), (48, 55, 142)
SHAPES = [
    (CYAN, [(100, 45), (176, 45), (176, 1120), (100, 1120)]),
    (CYAN, [(800, 45), (842, 45), (842, 98), (174, 789), (174, 695)]),
    (CYAN, [(385, 546), (432, 499), (842, 1024), (842, 1120), (828, 1120)]),
    (NAVY, [(840, 45), (915, 45), (915, 1120), (840, 1120)]),
    (NAVY, [(125, 45), (212, 45), (842, 695), (842, 789)]),
    (NAVY, [(583, 499), (633, 546), (190, 1120), (104, 1120)]),
]

big = [s * SS * K for s in SIZE]
rgb, alpha = Image.new("RGB", big, CYAN), Image.new("L", big, 0)
for color, pts in SHAPES:
    pts = [(x * SS * K, y * SS * K) for x, y in pts]
    ImageDraw.Draw(rgb).polygon(pts, fill=color)
    ImageDraw.Draw(alpha).polygon(pts, fill=255)
rgb.putalpha(alpha)
rgb.resize([s * K for s in SIZE], Image.LANCZOS).save(OUT)
