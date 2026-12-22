"""Shot 5 (15.5-20.0 s, 135 f): the same hospital corridor. A cleaner pours
Keep Klear onto a microfibre cloth and wipes the handrail; a glossy coat
follows the cloth. Then the drying countdown (length in kk/config.py).

  f1-8     whip-in (continues shot 4's whip pan)
  f4-32    the bottle tips and pours onto the cloth
  f35      cut to a front angle
  f34-84   wipe along the rail towards camera, coat 'paints' on behind it
  f86-135  camera swings to the treated rail; timer runs down, READY
Out-transition: GRAPHIC MATCH: same rail, same light -> shot 6.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from kk import config as C, util as U, sets, toon, props, anime
from shots.s01_hospital import lights

NAME, LENGTH = "S05_Application", 135
STILLS = [6, 20, 44, 66, 100, 128]

X0, X1 = 2.1, 3.9
WIPE0, WIPE1 = 34, 84
STAND_Y = 0.93
SCALE = 0.90                     # the cleaner is a little shorter than Jake's visitor
TOP = sets.RAIL_Z + sets.RAIL_R


def cloth_x(f):
    if f <= WIPE0:
        return X0
    t = min(1.0, (f - WIPE0) / (WIPE1 - WIPE0))
    s = U.smoothstep(t) * 0.35 + t * 0.65
    return X0 + (X1 - X0) * s + 0.035 * math.sin(t * math.pi * 8) * (1 - abs(2 * t - 1))


def ease(f, a, b):
    return U.smoothstep((f - a) / (b - a))


def build():
    sc = U.new_scene(NAME, LENGTH, "#F7FAFB")
    sets.hospital(sc)
    lights(sc, 3.0)
    rnd = random.Random(5)
    P = C.PALETTE

    # ---- the coat grows exactly under the cloth's trailing edge, then dries clear
    span = X1 + 0.10 - (X0 - 0.10)
    coat = sets.coating(sc, X0 - 0.10, X1 + 0.10)
    glow = coat.active_material.node_tree.nodes["GLOW"].outputs[0]
    for f, v in ((1, 0.50), (96, 0.50), (122, 0.10), (LENGTH, 0.10)):
        U.key(glow, "default_value", f, v)
    U.show(coat, WIPE0 + 1)

    # ---- cleaner faces the rail; everything is solved per frame from the cloth
    S = anime.build(sc, "staff", "Cleaner", loc=(X0, STAND_Y, 0), rot_z_deg=180, drop=("tie",))
    S.root.scale = (SCALE,) * 3
    anime.stand(S, 1)
    S.expression(1, "happy")
    S.blink(50, 0.0)
    S.ik("arm.L", 1, 1.0)
    S.ik("arm.R", 1, 1.0)
    S.rot("spine", 1, (13, 0, 0))
    S.rot("neck", 1, (8, 0, 0))
    S.rot("head", 1, (20, -8, 0))
    S.look(1, -4, 6)
    S.ctrl["elbow_pole.R"].location = (-0.75, 0.5, 1.2)
    S.ctrl["elbow_pole.L"].location = (0.8, 0.5, 1.1)
    S.fingers("R", 1, (0.20, 0.18, 0.20, 0.26), 0.1, spread=5)
    S.fingers("L", 1, (0.12, 0.05, 0.10, 0.20), 0.30, spread=9)
    cl = props.cloth(sc)
    btl = props.bottle(sc, "KK_Bottle_S05", (0, 0, 0), 1.0)
    btl.rotation_mode = "QUATERNION"
    for part in ("_cap", "_cap_ink"):
        ob = sc.objects[btl.name + part]
        ob.hide_render = ob.hide_viewport = True          # it is already open

    def to_char(p, x):
        """world point -> the cleaner's own space"""
        return Vector((-(p.x - x), -(p.y - STAND_Y), p.z)) / SCALE

    def dir_char(d):
        return Vector((-d.x, -d.y, d.z))

    label = Vector((-0.96, -0.28, 0.0)).normalized()        # label faces the camera
    lean = Vector((-0.28, 0.96, 0.0)).normalized()          # the bottle tips towards the rail
    grip = 0.085
    mouth_at = Vector((X0 - 0.045, sets.RAIL_Y - 0.012, TOP + 0.115))
    axis = lambda deg: Vector((0, 0, 1)) * math.cos(math.radians(deg)) + lean * math.sin(math.radians(deg))
    held0 = mouth_at - axis(118) * (0.2065 - grip)
    for f in range(1, LENGTH + 1):
        x = cloth_x(f) + 1.3 * ease(f, WIPE1 + 2, WIPE1 + 18)      # done: steps out of the timer's way
        after = ease(f, WIPE1 + 2, WIPE1 + 16)
        rub = 0.010 * math.sin(f * 0.8) if WIPE0 < f < WIPE1 else 0.0
        body_x = x - 0.10
        U.key(S.root, "location", f, (body_x, STAND_Y - after * 0.1, 0), "LINEAR")
        # cloth + right hand
        top = Vector((x, sets.RAIL_Y, TOP + 0.14 * after))
        U.key(cl, "location", f, top + Vector((0, -0.10 * after, 0)), "LINEAR")
        U.key(cl, "rotation_euler", f, (math.radians(3 * math.sin(f * 0.8)), 0, math.radians(2.5 * math.sin(f * 0.4))),
              "LINEAR")
        fdir = Vector((0.10, 0.96, -0.20)).normalized()
        wrist = top + Vector((0.045, rub - 0.10 * after, 0.028)) - fdir * 0.072
        S.hand_aim("R", f, to_char(wrist, body_x), dir_char(fdir), (0, 0, -1), "LINEAR")
        # bottle + left hand
        tilt = 12 + 106 * ease(f, 4, 13) - 100 * ease(f, 28, 37)
        away = ease(f, 31, 44)
        held = held0 + Vector((x - X0, 0, 0)) + Vector((-0.20, -0.25, -0.02)) * away + Vector((0, 0, 0.05)) * (1 - ease(f, 1, 9))
        a = axis(tilt)
        rot = Matrix((label.cross(a) * -1, label * -1, a)).transposed()       # columns: x, y (label is -Y), z
        if rot.determinant() < 0:
            rot = Matrix((label.cross(a), label * -1, a)).transposed()
        U.key(btl, "location", f, held - a * grip, "LINEAR")
        U.key(btl, "rotation_quaternion", f, rot.to_quaternion(), "LINEAR")
        over = a.cross(label).normalized()            # the side of the bottle that is up while it pours
        fd = (a - over * 0.06).normalized()           # hand lies along the bottle, fingers towards the neck
        wrist = held + over * 0.076 - a * 0.085
        S.hand_aim("L", f, to_char(wrist, body_x), dir_char(fd), dir_char(over * -1), "LINEAR")
        if f > WIPE0:
            U.key(coat, "scale", f, (max(0.001, min(1.0, (x - 0.05 - (X0 - 0.10)) / span)) if f < WIPE1 else 1.0, 1, 1),
                  "LINEAR")

    # ---- the pour: stream, wet patch, little splashes
    m_liq = toon.toon("POUR", "#C9EEFF", "#79C5EE", rim=0.55, rim_color="#FFFFFF", alpha=0.85, threshold=0.2)
    tip = mouth_at + axis(118) * 0.002 + Vector((0, 0, -0.008))
    drop_h = tip.z - TOP - 0.004
    bm = U.bm_lathe([(0.0030 + 0.0045 * (i / 12) ** 2 + 0.0007 * math.sin(i * 1.9), -drop_h * (1 - i / 12)) for i in range(13)], 20)
    stream = U.mesh_object(sc, "pour_stream", bm, m_liq)
    stream.location = tip
    U.show(stream, 12, 31)
    U.key(stream, "scale", 12, (1, 1, 0.02), "QUAD", "EASE_IN")
    U.key(stream, "scale", 15, (1, 1, 1))
    for f in range(16, 27, 2):
        U.key(stream, "scale", f, (1 + 0.14 * math.sin(f * 2.1), 1 + 0.14 * math.cos(f * 1.7), 1), "LINEAR")
    U.key(stream, "scale", 28, (0.9, 0.9, 1))
    U.key(stream, "scale", 30, (0.1, 0.1, 1))
    wet = U.mesh_object(sc, "wet_patch", U.bm_sphere(0.034, 32, 12, (1.25, 0.70, 0.12)),
                        toon.toon("WET", "#A9DDF5", "#6FB6DE", rim=0.4, alpha=0.7, threshold=0.2))
    wet.parent = cl
    wet.location = (-0.045, 0, 0.009)
    U.key(wet, "scale", 14, (0, 0, 0), "SINE", "EASE_OUT")
    U.key(wet, "scale", 30, (1, 1, 1))
    for i in range(14):
        d = U.mesh_object(sc, f"splash_{i}", U.bm_sphere(rnd.uniform(0.0022, 0.0045), 10, 8), m_liq)
        f0 = 15 + (i * 14) // 14
        U.show(d, f0, f0 + 9)
        s0 = Vector((X0 - 0.045, sets.RAIL_Y - 0.01, TOP + 0.014))
        v = Vector((rnd.uniform(-0.06, 0.06), rnd.uniform(-0.05, 0.03), 0))
        for k in range(9):
            t = k / 8
            U.key(d, "location", f0 + k, s0 + v * t + Vector((0, 0, 0.055 * t * (1 - t) * 4 * (0.5 + 0.5 * (i % 3) / 2))), "LINEAR")

    # ---- sparkles trail the cloth
    for i in range(20):
        f = WIPE0 + 6 + int(i * 2.4)
        x = cloth_x(f) - rnd.uniform(0.10, 0.34)
        if x < X0 - 0.05:
            continue
        props.sparkle(sc, f"coat_sparkle_{i}", (x, sets.RAIL_Y - 0.03, TOP + rnd.uniform(0.0, 0.03)), f,
                      size=rnd.uniform(0.022, 0.05), color=rnd.choice(("#FFFFFF", P["kk_sky"])),
                      rot=(math.radians(90), 0, math.radians(60)), life=14)
    for i in range(8):
        props.sparkle(sc, f"dry_sparkle_{i}", (X0 + 0.15 + i * 0.21, sets.RAIL_Y - 0.03, TOP + 0.01), 118 + i, size=0.055,
                      color="#FFFFFF", rot=(math.radians(90), 0, math.radians(30)), life=14)

    # ---- camera
    c0 = Vector((X0, sets.RAIL_Y, TOP))
    cam, aim = U.camera(sc, "CAM_S05", lens=42, loc=(0, 0, 0), target=c0, dof_fstop=3.2)
    U.key(aim, "location", 1, c0 + Vector((0.5, 2.2, 0.2)), "EXPO", "EASE_OUT")
    U.key(aim, "location", 8, c0 + Vector((-0.02, -0.07, 0.10)))
    U.key(aim, "location", 34, c0 + Vector((-0.02, -0.06, 0.085)), "CONSTANT")
    U.key(cam, "location", 1, c0 + Vector((-0.80, -0.34, 0.27)))
    U.key(cam, "location", 34, c0 + Vector((-0.72, -0.31, 0.24)), "CONSTANT")
    for f in (34.5, *range(42, WIPE1 + 1, 7)):         # cut between frames, or motion blur mixes both angles
        x = cloth_x(f)
        U.key(cam, "location", f, (x * 0.8 + X1 * 0.2 + 1.12, 0.62, 1.42), "LINEAR")
        U.key(aim, "location", f, (x - 0.10, 1.14, 1.17), "LINEAR")
    U.key(cam, "location", 90, (X1 + 1.05, 0.52, 1.40), "SINE", "EASE_IN_OUT")
    U.key(aim, "location", 90, (X1 - 0.2, 1.18, 1.12), "SINE", "EASE_IN_OUT")
    U.key(cam, "location", 106, (X1 - 0.18, 0.40, 1.24), "SINE", "EASE_OUT")
    U.key(aim, "location", 106, (X1 - 0.98, sets.RAIL_Y, 1.0), "SINE", "EASE_OUT")
    U.key(cam, "location", LENGTH, (X1 - 0.30, 0.46, 1.20))
    U.key(aim, "location", LENGTH, (X1 - 1.02, sets.RAIL_Y, 0.99))
    U.key(cam.data, "lens", 1, 42, "CONSTANT")
    U.key(cam.data, "lens", 34.5, 34, "CONSTANT")
    U.key(cam.data, "lens", LENGTH, 34)
    U.handheld(cam, 36, 86, amp=0.004, freq=0.4, seed=5)

    U.key(cam.data.dof, "aperture_fstop", 88, 3.2)
    U.key(cam.data.dof, "aperture_fstop", 100, 22.0)         # timer and rail both sharp
    props.countdown_hud(sc, cam, f_in=98, f_start=103, f_end=122, f_out=LENGTH + 8, dist=0.55, pos=(0.255, 0.115))
    sc.frame_set(1)
    return sc
