"""Shot 2 (4.0-7.5 s, 105 f): macro world. We are now ~40x closer: the rail is
a steel hill, Jake's fingers are giant cylinders. Bacteria pop up around his
fingers, then leap onto his skin as he lifts his hand.

In-transition: match cut from shot 1's hand-on-rail close-up (same angle).
Out-transition: camera pushes into a germ riding his fingertip until its
dark body fills the frame -> hard cut to the dark bedroom (shot 3).
"""
import math
import random

import bpy
from mathutils import Vector, Matrix, Euler

from kk import style, config as C, util as U, toon, props

NAME, LENGTH = "S02_Contamination", 105
STILLS = [1, 30, 66, 100]

RAIL_R = 1.0
FINGER_R = 0.34
FINGER_X = (-1.05, -0.36, 0.33, 1.0)


def finger_point(x, theta_deg, lift=0.0):
    """Point on the underside of a finger wrapped over the rail."""
    t = math.radians(theta_deg)
    rr = RAIL_R + lift
    return Vector((x, rr * math.sin(t), rr * math.cos(t)))


def build():
    sc = U.new_scene(NAME, LENGTH, "#D8E4EC")
    toon.gradient_world(sc, "#EAF2F7", "#B9CCD9")
    col = U.collection(sc, "MACRO")
    rnd = random.Random(7)

    # ---- the rail, now a brushed-steel hill
    m_steel = toon.toon("M_steel_macro", C.PALETTE["steel"], "#7D8A93", rim=0.45, spec=0.9, spec_size=0.5,
                        threshold=0.35, pattern="streaks", pattern_scale=6.0, pattern_strength=0.25)
    rail = U.mesh_object(sc, "RAIL_MACRO", U.bm_transform(U.bm_cylinder(RAIL_R, 30, 96), (0, 0, 0),
                                                          (0, math.radians(90), 0)), m_steel, col=col)
    toon.outline(rail, 0.02)

    # ---- Jake's hand (giant). Fingers wrap over the rail toward +Y.
    m_skin = toon.toon("M_skin_macro", C.JAKE["skin"], C.JAKE["skin_shade"], rim=0.25, rim_color="#FFE6D8",
                       threshold=0.25, pattern="rings", pattern_scale=2.2, pattern_strength=0.22)
    hand = U.empty(sc, "HAND_MACRO", (0, -2.6, 1.6), size=0.5, col=col)
    fingers = []
    for i, x in enumerate(FINGER_X):
        bm = None
        import bmesh
        bm = bmesh.new()
        pts = [finger_point(x, th, FINGER_R) for th in range(-70, 86, 12)]
        pts = [Vector((p.x, p.y, p.z)) - Vector(hand.location) for p in pts]
        for a, b in zip(pts[:-1], pts[1:]):
            props._append(bm, U.bm_limb(a, b, FINGER_R, FINGER_R * (0.98 if b.y < 0.6 else 0.94), 20, 8), 0)
        f = U.mesh_object(sc, f"finger_{i}", bm, m_skin, parent=hand, col=col)
        f.location = (0, 0, 0)
        toon.outline(f, 0.025)
        fingers.append(f)
    palm = U.mesh_object(sc, "palm", U.bm_transform(U.bm_capsule(0.6, 1.9, 32, 16), (0, -1.05, 0.75),
                                                    (0, math.radians(90), 0), (0.55, 1.0, 1.0)), m_skin,
                         parent=hand, col=col)
    toon.outline(palm, 0.025)
    sleeve = U.mesh_object(sc, "sleeve_macro", U.bm_limb((0, -2.4, 1.5), (0, -6.0, 3.2), 1.3, 1.5),
                           toon.toon("M_hoodie_macro", C.JAKE["hoodie"], C.JAKE["hoodie_shade"], rim=0.25),
                           parent=hand, col=col)
    toon.outline(sleeve, 0.03)

    # hand lift: peels off the rail, rotating up around the wrist
    U.key(hand, "location", 1, (0, -2.6, 1.6))
    U.key(hand, "rotation_euler", 1, (0, 0, 0))
    U.key(hand, "location", 42, (0, -2.6, 1.6), "QUART", "EASE_IN")
    U.key(hand, "rotation_euler", 42, (0, 0, 0), "QUART", "EASE_IN")
    U.key(hand, "location", 80, (0.3, -2.9, 3.2), "SINE", "EASE_OUT")
    U.key(hand, "rotation_euler", 80, (math.radians(24), 0, math.radians(4)), "SINE", "EASE_OUT")
    U.key(hand, "location", 105, (0.35, -3.0, 3.45))
    U.key(hand, "rotation_euler", 105, (math.radians(27), 0, math.radians(5)))

    # ---- bacteria on the rail: pop up in a ripple outward from the fingers
    kinds = ["rod", "rod", "coccus", "pink"]
    germs = []
    for i in range(34):
        x = rnd.uniform(-4.2, 4.2)
        th = rnd.uniform(-75, 70)
        if abs(x) < 1.5 and th > -45:   # keep the finger contact zone readable
            x += 1.6 * (1 if x >= 0 else -1)
        n = Vector((0, math.sin(math.radians(th)), math.cos(math.radians(th))))
        size = rnd.uniform(0.32, 0.5)
        pos = Vector((x, 0, 0)) + n * (RAIL_R + size * 0.22)
        q = Vector((0, 0, 1)).rotation_difference(n)
        e = (q @ Euler((0, 0, rnd.uniform(-1, 1) * math.pi)).to_quaternion()).to_euler()
        g = props.germ(sc, rnd.choice(kinds), f"germ_{i:02d}", pos, size, e, col=col, seed=i)
        dist = abs(x) + abs(th) / 40
        f_pop = 3 + int(dist * 4) + rnd.randint(0, 3)
        U.show(g, f_pop)
        U.key(g, "scale", f_pop, (0.01, 0.01, 0.01), "BACK", "EASE_OUT")
        U.key(g, "scale", f_pop + 8, (size, size, size))
        germs.append(g)

    # ---- jumpers: sit next to the fingers, leap onto the skin as the hand lifts
    jumpers = []
    targets = []
    for i in range(12):
        fi = i % 4
        x = FINGER_X[fi] + rnd.choice((-1, 1)) * rnd.uniform(0.28, 0.42)
        th = rnd.uniform(-40, 50)
        n = Vector((0, math.sin(math.radians(th)), math.cos(math.radians(th))))
        size = rnd.uniform(0.26, 0.36)
        start = Vector((x, 0, 0)) + n * (RAIL_R + size * 0.2)
        g = props.germ(sc, "rod" if i % 3 else "coccus", f"jumper_{i:02d}", start, size,
                       Vector((0, 0, 1)).rotation_difference(n).to_euler(), col=col, seed=100 + i)
        f_pop = 4 + rnd.randint(0, 10)
        U.show(g, f_pop)
        U.key(g, "scale", f_pop, (0.01, 0.01, 0.01), "BACK", "EASE_OUT")
        U.key(g, "scale", f_pop + 8, (size, size, size))
        # landing spot on the underside of the nearest finger, in hand space
        land_world = finger_point(FINGER_X[fi] + rnd.uniform(-0.15, 0.15), th + rnd.uniform(-10, 10), -0.1)
        land_local = land_world - Vector((0, -2.6, 1.6))
        jumpers.append((g, start, land_local, 50 + rnd.randint(0, 12)))
        targets.append(g)

    # bake the jumps: evaluate the hand's matrix each frame, arc from rail to skin
    for f in range(1, LENGTH + 1, 1):
        hm = U.world_matrix(sc, hand, f)
        for g, start, land_local, fj in jumpers:
            if f < fj - 1:
                continue
            land = hm @ land_local
            t = (f - fj) / 9.0
            if t <= 0:
                pos = start
            elif t < 1:
                s = U.smoothstep(t)
                pos = start.lerp(land, s) + Vector((0, 0, 0.9 * math.sin(math.pi * t)))
            else:
                pos = land
            U.key(g, "location", f, pos, "LINEAR")

    # ---- floating specks for depth
    m_speck = toon.flat("M_speck", "#FFFFFF", 1.0, alpha=0.6)
    for i in range(40):
        p = (rnd.uniform(-5, 5), rnd.uniform(-5, 3), rnd.uniform(0.5, 5))
        s = U.mesh_object(sc, f"speck_{i}", U.bm_sphere(rnd.uniform(0.015, 0.05), 8, 6), m_speck, col=col)
        s.location = p
        U.key(s, "location", 1, p, "LINEAR")
        U.key(s, "location", LENGTH, (p[0] + rnd.uniform(-0.4, 0.4), p[1] + 0.3, p[2] + rnd.uniform(0.1, 0.4)), "LINEAR")

    # ---- lights
    U.area_light(sc, "key", (5, -6, 7), (0, 0, 1), power=4000, size=4, color="#FFF6EA")
    U.area_light(sc, "rim", (-6, 5, 4), (0, 0, 1), power=2500, size=3, color="#BFE6FF")
    U.area_light(sc, "under", (0, -6, -1), (0, 0, 1), power=600, size=4, color="#E0ECFF")

    # ---- camera: grazing macro push-in, tilt up with the hand, dive into a germ
    hero = jumpers[1][0]
    cam, aim = U.camera(sc, "CAM_S02", lens=32, loc=(5.0, -4.2, 2.9), target=(0.3, -0.3, 1.3), dof_fstop=1.4)
    U.key(cam, "location", 1, (5.0, -4.2, 2.9))
    U.key(aim, "location", 1, (0.3, -0.3, 1.3))
    U.key(cam, "location", 44, (3.6, -3.4, 2.3))
    U.key(aim, "location", 44, (0.4, -0.2, 1.4))
    # drop below the lifting hand so we look up at the germs on his skin
    U.key(cam, "location", 74, (3.0, -3.6, 1.35))
    hp = U.world_matrix(sc, hero, 80).translation
    U.key(aim, "location", 76, hp)
    hp_end = U.world_matrix(sc, hero, LENGTH).translation
    view = (Vector((3.0, -3.6, 1.35)) - hp_end).normalized()
    U.key(aim, "location", LENGTH, hp_end)
    U.key(cam, "location", LENGTH, hp_end + view * 0.32, "EXPO", "EASE_IN")
    U.key(cam.data, "lens", 1, 32)
    U.key(cam.data, "lens", 76, 32, "EXPO", "EASE_IN")
    U.key(cam.data, "lens", LENGTH, 60)
    U.handheld(cam, 1, 70, amp=0.03, freq=0.5, seed=2)
    if style.MOB:   # sickly psychedelic swirl behind the germ reveal
        style.psy_background(sc, cam, "PSY_germs", ["#B5E48C", "#9B5DE5", "#76C893", "#F15BB5", "#CDB4DB"], 8, LENGTH + 1,
                             "swirl", spin=0.6, bands=1.5)
    sc.frame_set(1)
    return sc
