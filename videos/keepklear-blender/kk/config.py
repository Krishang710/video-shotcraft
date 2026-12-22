"""Global settings for the Keep Klear 30-second spot.

Everything that must stay identical across shots lives here: timing, render
format, brand palette, Jake's look. Change a value here and every shot follows.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
RENDERS = os.path.join(ROOT, "renders")

# ---------------------------------------------------------------- format
FPS = 30
RES_X, RES_Y = 1920, 1080
TOTAL_FRAMES = 900  # exactly 30.0 s at 30 fps

# Preview quality switch: KK_PREVIEW=1 renders at 50% with low samples.
PREVIEW = os.environ.get("KK_PREVIEW", "0") == "1"
RES_PERCENT = int(os.environ.get("KK_RES_PERCENT", "50" if PREVIEW else "100"))
EEVEE_SAMPLES = 8 if PREVIEW else 64

# ---------------------------------------------------------------- timeline
# (scene name, module in shots/, length in frames). Lengths must add to 900.
SHOTS = [
    ("S01_Hospital",     "s01_hospital",     120),  # 0.0 - 4.0 s
    ("S02_Contamination", "s02_contamination", 105),  # 4.0 - 7.5 s
    ("S03_SickInBed",    "s03_sick_in_bed",  105),  # 7.5 - 11.0 s
    ("S04_Reveal",       "s04_reveal",       135),  # 11.0 - 15.5 s
    ("S05_Application",  "s05_application",  135),  # 15.5 - 20.0 s
    ("S06_Sneeze",       "s06_sneeze",        90),  # 20.0 - 23.0 s
    ("S07_Science2D",    "s07_science_2d",   120),  # 23.0 - 27.0 s
    ("S08_Finale",       "s08_finale",        90),  # 27.0 - 30.0 s
]
assert sum(s[2] for s in SHOTS) == TOTAL_FRAMES, "shot lengths must total 900 frames"


def shot_offsets():
    """Global start frame (1-based) of every shot in the final edit."""
    out, f = {}, 1
    for name, _mod, length in SHOTS:
        out[name] = f
        f += length
    return out


# ---------------------------------------------------------------- palette (sRGB hex)
PALETTE = {
    # brand, sampled from the supplied logos
    "kk_navy":   "#1D2357",
    "kk_blue":   "#323C95",
    "kk_sky":    "#72C6EB",
    "poly_grey": "#61767F",
    "poly_blue": "#204D86",
    # world
    "outline":   "#1B1E33",
    "wall":      "#EEF2F3",
    "wall_band": "#BFE3DF",
    "floor":     "#C9D3D6",
    "floor_stripe": "#72C6EB",
    "ceiling":   "#F7F9FA",
    "steel":     "#B8C2C8",
    "door":      "#8FB7C9",
    "wood":      "#C99A6B",
    # germs
    "germ_green":  "#8BD448",
    "germ_purple": "#9B5DE5",
    "germ_pink":   "#F15BB5",
    "germ_dark":   "#2B2D42",
    # product
    "bottle_white": "#F4F7FA",
    "liquid":       "#9EDCF5",
}

CLOTH = "#FFD84D"   # sunny microfibre cloth: contrasts with the blue glove and coat
# The cast's wardrobe and hair colours live in tools/make_characters.py.

# ---------------------------------------------------------------- delivery
VIDEO_KBPS = 50_000          # H.264 bitrate of the final MP4

# ---------------------------------------------------------------- fonts
FONT_BOLD = os.path.join(ASSETS, "fonts", "Raleway-Bold.ttf")
FONT_LIGHT = os.path.join(ASSETS, "fonts", "Raleway-Light.ttf")

# ---------------------------------------------------------------- audio
SFX_DIR = os.path.join(ASSETS, "audio", "sfx")
MIX = os.path.join(ASSETS, "audio", "mix.wav")      # written by tools/mix_sfx.py

# ---------------------------------------------------------------- copy
DRY_MINUTES = 5                                   # countdown length, confirmed by the client
TAGLINE = "Clean that keeps working."             # headline of the client's poster
FINE_PRINT = ("On hard, non-porous surfaces. Supplements, does not replace,\n"
              "cleaning, disinfection or hand hygiene.")    # condensed from the poster's small print
