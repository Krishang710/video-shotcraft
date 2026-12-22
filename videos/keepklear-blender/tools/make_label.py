"""Draw the product label (assets/brand/label.png) as printed on the bottle in
the client's poster. Run with any Python that has Pillow.

Layout numbers are pixels measured on the poster's bottle; the front of the
label is the centre of the image, which wraps once around the bottle.
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
W, H = 4096, 1456
S = 2.006                       # texture pixels per poster pixel
CX, TOP = 412, 690              # label centre / top edge on the poster
INK, SKY, SMALL = (56, 63, 153), (62, 178, 226), (103, 109, 150)


def pt(x, y):
    return (W / 2 + (x - CX) * S, (y - TOP) * S)


def fit(path, text, width):
    size = 10
    while ImageFont.truetype(path, size + 1).getlength(text) < width:
        size += 1
    return ImageFont.truetype(path, size)


img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
d = ImageDraw.Draw(img)

mark = Image.open(os.path.join(A, "brand", "keepklear-mark.png")).convert("RGBA")
mark = mark.crop(mark.getbbox())
mh = int(172 * S)
mark = mark.resize((int(mark.width * mh / mark.height), mh), Image.LANCZOS)
img.alpha_composite(mark, (W // 2 - mark.width // 2, int(pt(0, 772)[1])))

bold = fit(os.path.join(A, "fonts", "Raleway-Bold.ttf"), "Keep", 230 * S)
light = ImageFont.truetype(os.path.join(A, "fonts", "Raleway-Light.ttf"), bold.size)
total = bold.getlength("Keep") + 8 * S + light.getlength("Klear")
x = W / 2 - total / 2
base = pt(0, 1080)[1]
d.text((x, base), "Keep", font=bold, fill=INK, anchor="ls")
d.text((x + bold.getlength("Keep") + 8 * S, base), "Klear", font=light, fill=SKY, anchor="ls",
       stroke_width=2, stroke_fill=SKY)

mont = os.path.join(A, "fonts", "Montserrat-Medium.ttf")
line2 = "rev\u00eatement transparent microbicide"
f = fit(mont, line2, 452 * S)
d.text((W / 2, pt(0, 1156)[1]), "microbicidal transparent coating", font=f, fill=SMALL, anchor="ms")
d.text((W / 2, pt(0, 1193)[1]), line2, font=f, fill=SMALL, anchor="ms")

for y, w in ((1244, 153), (1260, 121), (1276, 170), (1308, 137), (1324, 157), (1340, 105), (1372, 149), (1388, 89)):
    x0, y0 = pt(184, y - 4)
    d.rounded_rectangle([x0, y0, x0 + w * S, y0 + 8 * S], radius=4 * S, fill=(196, 200, 215))
for cx in (535, 604):
    c = [pt(cx, 1246), pt(cx + 31, 1282), pt(cx, 1318), pt(cx - 31, 1282)]
    d.line(c + c[:2], fill=(205, 60, 50), width=int(5 * S), joint="curve")

d.rectangle([0, 0, W, 5], fill=(205, 208, 214))
d.rectangle([0, H - 6, W, H], fill=(190, 194, 202))
img.convert("RGB").save(os.path.join(A, "brand", "label.png"))
