"""Shot 5 (15.5-20.0 s, 135 f): back in the same hospital corridor. A cleaner
mists Keep Klear onto a microfibre cloth and wipes the handrail; a glossy
sky-blue coat follows the cloth. Then a 5-minute drying countdown.

  f1-8     whip-in from the left (continues shot 4's whip pan)
  f6-20    bottle sprays a mist onto the cloth
  f20-84   wipe along the rail, scrub wobble, coat 'paints' on behind it
  f84-135  pull back to the treated rail; HUD timer 5:00 -> 0:00, READY
Out-transition: GRAPHIC MATCH: same rail, same angle -> shot 6.
"""
import math
import random

from mathutils import Vector

from kk import config as C, util as U, sets, toon, props

NAME, LENGTH = "S05_Application", 135
STILLS = [4, 14, 50, 100, 128]

X_START, X_END = 1.6, 4.4
WIPE_F0, WIPE_F1 = 20, 84


def build():
    sc = U.new_scene(NAME, LENGTH, "#F7FAFB")
    H = sets.hospital(sc)
    rnd = random.Random(5)
    P = C.PALETTE
    U.sun(sc, "key_sun", (55, 0, 120), strength=2.2, color="#FFF8EE")
    U.area_light(sc, "rail_key", (3.0, -0.4, 2.2), (3.0, 1.3, 0.9), power=400, size=1.2)

    top = sets.RAIL_Z + sets.RAIL_R
    coat = sets.coating(sc, X_START, X_END + 0.6)
    U.key(coat, "scale", 1, (0.001, 1, 1), "LINEAR")
    U.key(coat, "scale", WIPE_F0, (0.001, 1, 1), "LINEAR")
    glow = coat.active_material.node_tree.nodes["GLOW"].outputs[0]
    U.key(glow, "default_value", WIPE_F0, 0.35)
    U.key(glow, "default_value", 100, 0.35)
    U.key(glow, "default_value", 124, 0.08)     # it 'dries' clear

    # ---- cleaner's hand + cloth riding the rail
    hand = props.gloved_hand(sc, "Cleaner")
    path = []
    for f in range(1, LENGTH + 1):
        if f <= WIPE_F0:
            x = X_START - 0.05
        elif f <= WIPE_F1:
            t = (f - WIPE_F0) / (WIPE_F1 - WIPE_F0)
            x = X_START + (X_END - X_START) * (t - 0.05 * math.sin(2 * math.pi * t * 4)) if t < 1 else X_END
        else:
            x = X_END
        scrub = 0.012 * math.sin(f * 0.9) if WIPE_F0 < f < WIPE_F1 else 0.0
        lift = 0.0 if f < WIPE_F1 + 4 else min(1.2, (f - WIPE_F1 - 4) * 0.05)
        U.key(hand, "location", f, (x + lift * 0.3, sets.RAIL_Y + scrub - lift * 0.6, top + lift), "LINEAR")
        U.key(hand, "rotation_euler", f, (0, math.radians(4 * math.sin(f * 0.5)), 0), "LINEAR")
        path.append(x)
        if WIPE_F0 <= f:
            # the coat ends exactly under the cloth's trailing edge
            U.key(coat, "scale", f, (max(0.001, min(1.0, (x - X_START + 0.05) / (X_END + 0.6 - X_START))), 1, 1),
                  "LINEAR")
    U.key(coat, "scale", WIPE_F1 + 6, (1.0, 1, 1), "SINE", "EASE_OUT")
    # sparkles trail the cloth
    for i in range(16):
        f = WIPE_F0 + 4 + i * 4
        x = path[min(f, LENGTH) - 1] - 0.08
        props.sparkle(sc, f"coat_sparkle_{i}", (x - rnd.uniform(0, 0.25), sets.RAIL_Y - 0.03, top + rnd.uniform(0.0, 0.03)),
                      f, size=rnd.uniform(0.012, 0.02), color=rnd.choice(("#FFFFFF", P["kk_sky"])),
                      rot=(math.radians(90), 0, math.radians(-30)), life=10)

    # ---- the bottle sweeps in, mists the cloth, sweeps out
    btl = props.bottle(sc, "KK_Bottle_S05", (X_START + 0.34, sets.RAIL_Y - 0.03, top + 0.03), 1.0)
    btl.rotation_euler = (math.radians(35), 0, math.radians(-90))   # nozzle aims down-left at the cloth
    U.key(btl, "location", 1, (X_START + 0.9, sets.RAIL_Y - 0.3, top + 0.45), "QUART", "EASE_OUT")
    U.key(btl, "location", 8, (X_START + 0.34, sets.RAIL_Y - 0.03, top + 0.03))
    U.key(btl, "location", 18, (X_START + 0.34, sets.RAIL_Y - 0.03, top + 0.03), "QUART", "EASE_IN")
    U.key(btl, "location", 26, (X_START + 1.0, sets.RAIL_Y - 0.3, top + 0.5))
    U.hide_tree(btl, 1, 27)
    nozzle = U.world_matrix(sc, btl, 10) @ Vector((0, -0.12, 0.315))
    m_mist = toon.flat("MIST", "#DFF4FD", 1.2, alpha=0.55)
    for i in range(26):
        d = U.mesh_object(sc, f"mist_{i}", U.bm_sphere(rnd.uniform(0.004, 0.009), 8, 6), m_mist)
        f0 = 9 + rnd.randint(0, 7)
        end = Vector((X_START + rnd.uniform(-0.08, 0.06), sets.RAIL_Y + rnd.uniform(-0.05, 0.05), top + rnd.uniform(0.02, 0.06)))
        U.show(d, f0, f0 + 7)
        U.key(d, "location", f0, nozzle, "LINEAR")
        U.key(d, "location", f0 + 6, end)

    # ---- camera: whip-in, follow the cloth, pull back for the timer
    cam, aim = U.camera(sc, "CAM_S05", lens=40, loc=(X_START + 0.35, 0.65, 1.15),
                        target=(X_START, sets.RAIL_Y, top), dof_fstop=2.8)
    U.key(aim, "location", 1, (X_START - 2.5, sets.RAIL_Y - 0.6, top + 0.3), "EXPO", "EASE_OUT")
    U.key(aim, "location", 8, (X_START + 0.12, sets.RAIL_Y, top))
    U.key(cam, "location", 1, (X_START + 0.4, 0.62, 1.18))
    U.key(cam, "location", WIPE_F0, (X_START + 0.45, 0.66, 1.15), "SINE", "EASE_IN_OUT")
    for f in range(WIPE_F0 + 8, WIPE_F1 + 1, 8):
        x = path[f - 1]
        U.key(aim, "location", f, (x - 0.05, sets.RAIL_Y, top), "LINEAR")
        U.key(cam, "location", f, (x + 0.45, 0.66, 1.15), "LINEAR")
    U.key(cam, "location", 108, (X_END + 1.4, 0.25, 1.3), "SINE", "EASE_IN_OUT")
    U.key(aim, "location", 108, ((X_START + X_END) / 2 + 0.4, sets.RAIL_Y, top - 0.02), "SINE", "EASE_IN_OUT")
    U.key(cam, "location", LENGTH, (X_END + 1.25, 0.3, 1.25))
    U.key(cam.data, "lens", 1, 40)
    U.key(cam.data, "lens", WIPE_F1, 40)
    U.key(cam.data, "lens", 108, 32)

    # ---- HUD drying timer (camera-locked)
    props.countdown_hud(sc, cam, f_in=90, f_start=96, f_end=120, f_out=LENGTH + 8, dist=1.0, pos=(0.26, 0.11))
    return sc
