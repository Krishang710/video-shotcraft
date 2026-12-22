"""Shot 6 (20.0-23.0 s, 90 f): a visitor next to the treated rail sneezes.
Slow-motion droplets arc through the air and land on the rail; each impact
lights the invisible Keep Klear coat with a sky-blue ripple.

  f1-20   idle, nose twitch      f20-38 inhale (head back)
  f40     SNEEZE (snap forward, droplets burst, small camera kick)
  f44-72  slow-mo flight, impacts + coat ripples
  f66-90  camera dollies in toward the impact zone
Out-transition: ZOOM-THROUGH: shot 7 continues the push into the surface,
switching to the 2D scientific view.
"""
import math
import random

from mathutils import Vector

from kk import style, config as C, util as U, sets, jake, toon, props

NAME, LENGTH = "S06_Sneeze", 90
STILLS = [16, 34, 44, 62, 88]

VX = 6.0          # visitor x
VY = 0.62         # visitor y (faces the rail, +Y)


def build():
    sc = U.new_scene(NAME, LENGTH, "#F7FAFB")
    H = sets.hospital(sc, coated=True)
    rnd = random.Random(6)
    P = C.PALETTE
    U.sun(sc, "key_sun", (55, 0, 120), strength=2.2, color="#FFF8EE")
    U.area_light(sc, "char_key", (8.5, -0.6, 2.3), (6.0, 0.8, 1.3), power=500, size=1.5)
    U.area_light(sc, "rim", (4.5, 1.2, 2.2), (6.0, 0.6, 1.5), power=300, size=0.8, color="#CFEFFF")
    coat = H["coating"]
    glow = coat.active_material.node_tree.nodes["GLOW"].outputs[0]
    U.key(glow, "default_value", 1, 0.06)

    # ---- the visitor (same character system, different look) faces the rail
    V = jake.build(sc, "Visitor", look=C.VISITOR, loc=(VX, VY, 0), rot_z_deg=110)   # 3/4 to camera, sneezing toward the rail
    jake.stand(V, 1)
    V.expression(1, "neutral")
    V.expression(16, "neutral")
    V.expression(22, "inhale")
    V.expression(38, "inhale")
    V.expression(40, "sneeze", "EXPO")
    V.expression(56, "sneeze")
    V.expression(70, "surprise")
    for b, frames in {
        "head":  ((1, (0, 0, 0)), (20, (0, 0, 0)), (36, (-14, 0, 0)), (40, (30, 0, 0)), (52, (24, 0, 0)), (75, (5, 0, 0))),
        "chest": ((1, (0, 0, 0)), (20, (0, 0, 0)), (36, (-6, 0, 0)), (40, (16, 0, 0)), (52, (12, 0, 0)), (75, (2, 0, 0))),
        "neck":  ((20, (0, 0, 0)), (36, (-4, 0, 0)), (40, (10, 0, 0)), (75, (0, 0, 0))),
    }.items():
        for f, r in frames:
            V.rot(b, f, r, "EXPO" if f == 40 else "BEZIER", "EASE_OUT")
    for s, sx in (("L", 1), ("R", -1)):
        V.rot(f"upper_arm.{s}", 20, (0, 0, -5 * sx))
        V.rot(f"upper_arm.{s}", 36, (-10, 0, -14 * sx))
        V.rot(f"upper_arm.{s}", 42, (8, 0, -3 * sx))
    V.hips(20, (0, 0, -0.01), (0, 0, 0))
    V.hips(36, (0, 0.03, 0.0), (0, 0, 0))
    V.hips(41, (0, -0.03, -0.02), (0, 0, 0), "EXPO")

    # ---- droplets: burst from the mouth at f40, ballistic, slow-motion
    mo = V.parts["mouth"]   # part origins sit at the character root, so use the mesh centre
    centre = sum((v.co for v in mo.data.vertices), Vector()) / len(mo.data.vertices)
    mouth = U.world_matrix(sc, mo, 40) @ centre + Vector((0.02, 0.02, -0.01))
    top = sets.RAIL_Z + sets.RAIL_R
    for i in range(46):
        r = rnd.uniform(0.006, 0.016)
        d = props.droplet(sc, f"droplet_{i}", r)
        f0 = 40 + rnd.randint(0, 3)
        lands = i < 30
        if lands:
            hit = Vector((VX + 0.45 + rnd.uniform(-0.45, 0.45), sets.RAIL_Y + rnd.uniform(-0.012, 0.01), top - 0.004))
            dur = rnd.randint(20, 30)
        else:  # misses: drifts past, falls toward the floor
            hit = Vector((VX + 0.6 + rnd.uniform(-0.7, 0.7), sets.RAIL_Y - rnd.uniform(0.05, 0.3), rnd.uniform(0.2, 0.7)))
            dur = rnd.randint(30, 45)
        arc = rnd.uniform(0.08, 0.2)
        U.show(d, f0)
        for k in range(dur + 1):
            t = k / dur
            # fast out of the mouth, slowing (slow-mo feel), gravity arc
            s = 1 - (1 - t) ** 2.2
            p = mouth.lerp(hit, s) + Vector((0, 0, arc * math.sin(math.pi * s) * (1 - s * 0.5)))
            U.key(d, "location", f0 + k, p, "LINEAR")
        if lands:
            fl = f0 + dur
            U.key(d, "scale", fl, (1, 1, 1))
            U.key(d, "scale", fl + 3, (1.5, 1.5, 0.35), "BACK", "EASE_OUT")   # splat
            props.ring_pulse(sc, f"ripple_{i}", hit + Vector((0, 0, 0.001)), fl, radius=0.05 + r * 2, life=12,
                             thickness=0.06)
            if i % 3 == 0:
                props.sparkle(sc, f"hit_sparkle_{i}", hit + Vector((0, -0.01, 0.02)), fl + 1, size=0.03,
                              color=P["kk_sky"], rot=(math.radians(90), 0, math.radians(150)), life=10)
    # the whole coat answers: a flash of glow as droplets land
    U.key(glow, "default_value", 58, 0.06)
    U.key(glow, "default_value", 64, 0.55, "EXPO", "EASE_OUT")
    U.key(glow, "default_value", 80, 0.22)

    # ---- camera: 3/4 from down the corridor, kick on the sneeze, dolly to the rail
    cam, aim = U.camera(sc, "CAM_S06", lens=35, loc=(8.0, -0.25, 1.35), target=(VX - 0.1, 0.9, 1.25), dof_fstop=4.0)
    U.key(cam, "location", 1, (8.0, -0.25, 1.35), "LINEAR")
    U.key(cam, "location", 38, (7.8, -0.15, 1.33))
    U.key(cam, "location", 41, (7.86, -0.18, 1.36), "EXPO", "EASE_OUT")   # kick
    U.key(cam, "location", 50, (7.75, -0.1, 1.32))
    U.key(aim, "location", 1, (VX - 0.1, 0.9, 1.25))
    U.key(aim, "location", 48, (VX - 0.1, 0.9, 1.2))
    U.key(aim, "location", 70, (VX + 0.45, sets.RAIL_Y, top), "SINE", "EASE_IN_OUT")
    U.key(cam, "location", LENGTH, (VX + 0.95, sets.RAIL_Y - 0.4, top + 0.18), "EXPO", "EASE_IN")
    U.key(aim, "location", LENGTH, (VX + 0.5, sets.RAIL_Y, top))
    U.key(cam.data, "lens", 60, 35)
    U.key(cam.data, "lens", LENGTH, 50, "EXPO", "EASE_IN")
    U.handheld(cam, 1, 40, amp=0.004, freq=0.4, seed=6)
    if style.MOB:   # the sneeze gets an anime speed-line freeze
        style.psy_background(sc, cam, "PSY_sneeze", ["#FFF3C4", "#FFFFFF", "#FFD6E0", "#FFFFFF"], 38, 56, "speed",
                             spin=0.3, bands=6, dist=2.8)
    sc.frame_set(1)
    return sc
