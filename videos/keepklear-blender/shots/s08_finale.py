"""Shot 8 (27.0-30.0 s, 90 f): cinematic product shot + end card.

  f1-14   opens tight on the white label (matches shot 7's white iris)
          and pulls back fast to the hero framing
  f10-60  slow push + orbit, light sweep, glints
  f22-50  logo lock-up builds: mark, Keep, Klear, 'by Polyamyna', tagline
  f60-90  hold on the end card (brand needs ~1 s of clean hold)
"""
import math
import random

from mathutils import Vector

from kk import config as C, util as U, sets, toon, props

NAME, LENGTH = "S08_Finale", 90
STILLS = [1, 12, 40, 89]

BOTTLE_SCALE = 3.9
BX = -0.55          # bottle sits on the left third; lock-up on the right


def build():
    sc = U.new_scene(NAME, LENGTH, "#FFFFFF")
    S = sets.studio(sc)
    rnd = random.Random(8)
    P = C.PALETTE
    for k in ("floor", "pedestal", "ped_ring"):
        S[k].location.x += BX
    btl = props.bottle(sc, "KK_Bottle", (BX, 0, 0.3), BOTTLE_SCALE)
    U.key(btl, "rotation_euler", 1, (0, 0, math.radians(-25)), "LINEAR")
    U.key(btl, "rotation_euler", LENGTH, (0, 0, math.radians(14)), "LINEAR")

    # light (same as the reveal, so the product looks identical)
    U.area_light(sc, "key", (BX - 1.8, -2.4, 2.6), (BX, 0, 0.8), power=900, size=1.5)
    props.key_sweep(sc, 12, 40)
    props.ribbon(sc, "ribbon_back", lambda u: (-4.2 + 8.4 * u, 1.9, 1.62 - 1.40 * U.smoothstep((u - 0.18) / 0.42) + 0.06 * math.sin(u * 7)), 0.42, 1, 20)
    props.ribbon(sc, "ribbon_front", lambda u: (-4.4 + 8.8 * u, 1.3, 0.62 - 0.44 * U.smoothstep(u / 0.55) + 0.05 * math.sin(u * 9)), 0.24, 4, 28)

    # ---- lock-up on the right
    logo = props.logo_lockup(sc, "LOGO_END", (0.62, -0.35, 1.16), height=0.17)
    order = [("mark", 22), ("keep", 27), ("klear", 31), ("by", 38), ("poly", 40)]
    for k, f in order:
        ob = logo[k]
        U.show(ob, f)
        if k == "mark":
            U.key(ob, "rotation_euler", f, (0, math.radians(-180), 0), "QUART", "EASE_OUT")
            U.key(ob, "rotation_euler", f + 12, (0, 0, 0))
        U.key(ob, "scale", f, (0, 0, 0), "BACK", "EASE_OUT")
        U.key(ob, "scale", f + 10, (1, 1, 1))
    if C.TAGLINE:
        tag = U.text(sc, "tagline", C.TAGLINE, 0.085, (0.62 + 0.13, -0.35, 0.80),
                     material=toon.flat("END_tag", P["kk_navy"]), bold=True, spacing=1.05)
        U.show(tag, 46)
        U.key(tag, "scale", 46, (1, 0, 1), "EXPO", "EASE_OUT")
        U.key(tag, "scale", 56, (1, 1, 1))
    bar = U.mesh_object(sc, "END_bar", U.bm_box(0.9, 0.001, 0.006), toon.flat("END_bar", P["kk_sky"]))
    bar.location = (0.75, -0.35, 0.915)
    U.show(bar, 42)
    U.key(bar, "scale", 42, (0, 1, 1), "EXPO", "EASE_OUT")
    U.key(bar, "scale", 54, (1, 1, 1))

    fp = U.text(sc, "fine_print", C.FINE_PRINT, 0.027, (0.75, -0.35, 0.350), material=toon.flat("END_fine", "#33405F"), bold=False)
    U.show(fp, 46)

    for i in range(10):
        a = rnd.uniform(0, 2 * math.pi)
        props.sparkle(sc, f"glint_{i}", (BX + 0.4 * math.cos(a), -0.35, rnd.uniform(0.5, 1.2)), 10 + rnd.randint(0, 60),
                      size=rnd.uniform(0.03, 0.07), color=rnd.choice(("#FFFFFF", P["kk_sky"])), life=12)

    # ---- camera: start on the white label, pull back, slow push
    label = Vector((BX, -0.18, 0.3 + BOTTLE_SCALE * 0.098))       # the Keep Klear mark on the label
    cam, aim = U.camera(sc, "CAM_S08", lens=40, loc=(0, 0, 0), target=label, dof_fstop=8)
    U.key(cam, "location", 1, label + Vector((0.03, -0.3, 0.0)), "EXPO", "EASE_OUT")
    U.key(aim, "location", 1, label, "EXPO", "EASE_OUT")
    U.key(cam, "location", 16, (0.15, -3.3, 1.0))
    U.key(aim, "location", 16, (0.15, 0, 0.82))
    U.key(cam, "location", 70, (0.08, -3.0, 0.98), "SINE", "EASE_OUT")
    U.key(aim, "location", 70, (0.12, 0, 0.84), "SINE", "EASE_OUT")
    U.key(cam, "location", LENGTH, (0.08, -3.0, 0.98))
    U.key(cam.data, "lens", 1, 30)
    U.key(cam.data, "lens", 16, 40)
    return sc
