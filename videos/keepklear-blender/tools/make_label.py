"""Generate the product label texture (assets/brand/label.png) with Pillow.

Run with any Python that has Pillow:  python tools/make_label.py
The label wraps 360 degrees around the bottle; the front is the centre.
Swap this for the real packaging artwork when available (same file name).
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
W, H = 2048, 1024
NAVY, BLUE, SKY = (29, 35, 87), (50, 60, 149), (114, 198, 235)

img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
d = ImageDraw.Draw(img)
bold = ImageFont.truetype(os.path.join(A, "fonts", "Raleway-Bold.ttf"), 150)
light = ImageFont.truetype(os.path.join(A, "fonts", "Raleway-Light.ttf"), 150)
small = ImageFont.truetype(os.path.join(A, "fonts", "Raleway-Bold.ttf"), 44)
tiny = ImageFont.truetype(os.path.join(A, "fonts", "Raleway-Light.ttf"), 34)

# top and bottom brand bands
d.rectangle([0, 0, W, 70], fill=SKY)
d.rectangle([0, H - 150, W, H], fill=NAVY)

cx = W // 2
mark = Image.open(os.path.join(A, "brand", "keepklear-mark.png")).convert("RGBA")
mh = 300
mark = mark.resize((int(mark.width * mh / mark.height), mh), Image.LANCZOS)
img.alpha_composite(mark, (cx - mark.width // 2, 140))

tw_keep = d.textlength("Keep", font=bold)
tw_klear = d.textlength("Klear", font=light)
sp = d.textlength(" ", font=bold)
x0 = cx - (tw_keep + sp + tw_klear) / 2
d.text((x0, 470), "Keep", font=bold, fill=BLUE)
d.text((x0 + tw_keep + sp, 470), "Klear", font=light, fill=SKY)
sub = "SURFACE COATING"
d.text((cx - d.textlength(sub, font=small) / 2, 680), sub, font=small, fill=NAVY)
line = "Wipe on  \u00b7  Dry 5 min  \u00b7  Stay protected"
d.text((cx - d.textlength(line, font=tiny) / 2, 760), line, font=tiny, fill=(90, 100, 130))

poly = Image.open(os.path.join(A, "brand", "polyamyna-logo.png")).convert("RGBA")
ph = 70
poly = poly.resize((int(poly.width * ph / poly.height), ph), Image.LANCZOS)
# white version of the Polyamyna logo for the navy band
r, g, b, a = poly.split()
white = Image.merge("RGBA", (a.point(lambda v: 255), a.point(lambda v: 255), a.point(lambda v: 255), a))
img.alpha_composite(white, (cx - white.width // 2, H - 150 + (150 - ph) // 2))
d.text((W - 260, H - 110), "500 mL", font=small, fill=(255, 255, 255))

img.convert("RGB").save(os.path.join(A, "brand", "label.png"))
print("wrote", os.path.join(A, "brand", "label.png"))
