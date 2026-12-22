"""Shot 4 (11.0-15.5 s, 135 f): "What if we could prevent this?" then the
product reveal.

  f1-48   kinetic type pops in word by word on a bright white set
  f50-62  words blast outward past the camera, a sky-blue shockwave ring
  f58-88  the Keep Klear bottle spins up out of a light ring on the pedestal
  f88-135 slow hero orbit, light sweep, "Introducing" + Keep Klear lock-up
  f126+   WHIP PAN right (motion blur) -> shot 5 whips in from the left
"""
import math
import random

from mathutils import Vector

from kk import style, config as C, util as U, sets, toon, props

NAME, LENGTH = "S04_Reveal", 135
STILLS = [1, 30, 56, 75, 110, 132]

LINE1 = ["What", "if", "we", "could"]
LINE2 = ["prevent", "this?"]
BOTTLE_SCALE = 3.0


def _words(sc, words, z, size, start, accent=(), y=-1.2):
    P = C.PALETTE
    m_main = toon.flat("T_navy", P["kk_navy"])
    m_acc = toon.flat("T_sky", P["kk_sky"])
    obs = [U.text(sc, "W_" + w.strip("?"), w, size, (0, y, z), material=m_acc if w in accent else m_main)
           for w in words]
    sc.view_layers[0].update()
    gap = size * 0.28
    total = sum(o.dimensions.x for o in obs) + gap * (len(obs) - 1)
    x = -total / 2
    for i, o in enumerate(obs):
        w = o.dimensions.x
        o.location.x = x + w / 2
        x += w + gap
        f = start + i * 5
        U.key(o, "scale", f, (0, 0, 0), "BACK", "EASE_OUT")
        U.key(o, "scale", f + 9, (1, 1, 1))
        U.key(o, "location", f, (o.location.x, y, z - size * 0.3), "BACK", "EASE_OUT")
        U.key(o, "location", f + 9, (o.location.x, y, z))
    return obs


def build():
    sc = U.new_scene(NAME, LENGTH, "#FFFFFF")
    S = sets.studio(sc, top="#FFFFFF", bottom="#D6EEF9")
    rnd = random.Random(4)
    P = C.PALETTE

    # ---- kinetic type (sits in front of the pedestal, at y=-1.2)
    words = _words(sc, LINE1, 1.18, 0.2, 4) + _words(sc, LINE2, 0.86, 0.26, 26, accent=("prevent",))
    for i, o in enumerate(words):
        p = Vector(o.location)
        out = Vector((p.x * 3.5 + rnd.uniform(-0.3, 0.3), -4.5, p.z + (p.z - 1.0) * 3))
        f0 = 50 + (i % 3)
        U.key(o, "location", f0, p, "EXPO", "EASE_IN")
        U.key(o, "location", f0 + 10, out)
        U.key(o, "rotation_euler", f0, o.rotation_euler, "EXPO", "EASE_IN")
        U.key(o, "rotation_euler", f0 + 10, (o.rotation_euler[0] + rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0))
        U.show(o, 1, f0 + 11)

    # shockwave ring in the type plane, then the pedestal ring lights up
    props.ring_pulse(sc, "shock", (0, -1.2, 1.0), 52, radius=2.6, life=14, rot=(math.radians(90), 0, 0),
                     thickness=0.03)
    ring_mat, ring_glow = props.keyable_emission("S_ring_glow", P["kk_sky"], 1.0)
    S["ped_ring"].data.materials[0] = ring_mat
    U.key(ring_glow, "default_value", 56, 1.0)
    U.key(ring_glow, "default_value", 62, 6.0, "EXPO", "EASE_OUT")
    U.key(ring_glow, "default_value", 90, 1.6)
    for i, f in enumerate((60, 64, 68)):
        props.ring_pulse(sc, f"ped_wave_{i}", (0, 0, 0.31), f, radius=1.4 + i * 0.4, life=16, thickness=0.02)

    # ---- the bottle spins up out of the ring
    btl = props.bottle(sc, "KK_Bottle", (0, 0, 0.3), BOTTLE_SCALE)
    U.key(btl, "scale", 58, (0, 0, 0), "BACK", "EASE_OUT")
    U.key(btl, "scale", 76, (BOTTLE_SCALE,) * 3)
    U.key(btl, "rotation_euler", 58, (0, 0, math.radians(-720 - 20)), "QUART", "EASE_OUT")
    U.key(btl, "rotation_euler", 88, (0, 0, math.radians(-20)), "SINE", "EASE_IN_OUT")
    U.key(btl, "rotation_euler", LENGTH, (0, 0, math.radians(8)))
    U.key(btl, "location", 58, (0, 0, 0.3), "BACK", "EASE_OUT")
    U.key(btl, "location", 76, (0, 0, 0.3))
    # glints around it
    for i in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.35, 0.75)
        props.sparkle(sc, f"glint_{i}", (r * math.cos(a), -0.3 + r * math.sin(a) * 0.4, rnd.uniform(0.4, 1.3)),
                      70 + rnd.randint(0, 50), size=rnd.uniform(0.04, 0.09), color=rnd.choice(("#FFFFFF", P["kk_sky"])),
                      life=12)

    # ---- "Introducing" + Keep Klear lock-up above the bottle
    intro = U.text(sc, "T_intro", "INTRODUCING", 0.075, (0, -0.6, 1.62), material=toon.flat("T_grey", P["poly_grey"]),
                   bold=False, spacing=1.6)
    U.show(intro, 92)
    U.key(intro, "scale", 92, (0, 1, 1), "EXPO", "EASE_OUT")
    U.key(intro, "scale", 104, (1, 1, 1))
    logo = props.logo_lockup(sc, "LOGO_S04", (0, -0.6, 1.42), height=0.13, with_poly=False)
    for i, k in enumerate(("mark", "keep", "klear")):
        ob = logo[k]
        f = 96 + i * 4
        U.show(ob, f)
        U.key(ob, "scale", f, (0, 0, 0), "BACK", "EASE_OUT")
        U.key(ob, "scale", f + 10, (1, 1, 1))

    # ---- lights: key, two sky-blue rims, and a sweep that slides a highlight across the bottle
    U.area_light(sc, "key", (-1.8, -2.4, 2.6), (0, 0, 0.8), power=900, size=1.5)
    U.area_light(sc, "rim_L", (-1.6, 1.4, 1.4), (0, 0, 0.8), power=700, size=0.8, color="#9EDCF5")
    U.area_light(sc, "rim_R", (1.6, 1.4, 1.4), (0, 0, 0.8), power=700, size=0.8, color="#9EDCF5")
    sweep = U.area_light(sc, "sweep", (-2.5, -1.6, 1.0), (0, 0, 0.8), power=1200, size=0.3, size_y=2.0)
    U.key(sweep, "location", 84, (-2.5, -1.6, 1.0))
    U.key(sweep, "location", 112, (2.5, -1.6, 1.0))

    # ---- camera
    cam, aim = U.camera(sc, "CAM_S04", lens=40, loc=(0, -4.6, 1.05), target=(0, -1.2, 1.0), dof_fstop=5.6)
    U.key(cam, "location", 1, (0, -4.6, 1.05))
    U.key(aim, "location", 1, (0, -1.2, 1.0))
    U.key(cam, "location", 48, (0, -4.3, 1.05), "LINEAR")
    U.key(cam, "location", 60, (0.2, -3.6, 1.0), "EXPO", "EASE_OUT")
    U.key(aim, "location", 50, (0, -1.2, 1.0), "EXPO", "EASE_IN_OUT")
    U.key(aim, "location", 64, (0, 0, 0.95))
    U.key(cam, "location", 88, (0.1, -3.4, 1.05))
    # slow orbit
    U.key(cam, "location", 124, (1.1, -3.2, 1.15))
    U.key(aim, "location", 124, (0, 0, 1.0))
    # whip pan out to the right
    U.key(aim, "location", 126, (0.05, 0, 1.0), "EXPO", "EASE_IN")
    U.key(aim, "location", LENGTH, (6.0, -1.5, 1.0))
    if style.MOB:   # speed lines behind the question, a brand-coloured burst on the reveal
        style.psy_background(sc, cam, "PSY_question", ["#FFFFFF", "#E3F4FC"], 1, 50, "speed", spin=0.15, bands=5)
        style.psy_background(sc, cam, "PSY_reveal", ["#72C6EB", "#FFFFFF", "#323C95", "#FFFFFF"], 56, 80, "swirl",
                             spin=2.0, bands=2.5)
    return sc
