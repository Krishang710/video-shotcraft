"""Shot 1 (0.0-4.0 s, 120 f): Jake walks the hospital corridor and rests his
hand on the metal handrail.

Camera: low 3/4 tracking shot that drifts back with him, then a fast push-in
that lands on his hand on the rail at f112-120.
Out-transition: MATCH CUT on the hand -> shot 2 opens on the same hand, same
angle, at macro scale.
"""
import math

from mathutils import Vector

from kk import config as C, util as U, sets, anime

NAME, LENGTH = "S01_Hospital", 120
STILLS = [1, 40, 76, 100, 120]

WALK_END = 88
DIST = 1.2 * 2.2             # whole strides -> both feet planted when he stops
PATH_Y = 0.98                # walking line (rail at y=1.32)

# how the hand lies on the rail (character space: x = left, -y = forward)
FINGERS = Vector((0.84, -0.52, 0.05)).normalized()
PALM = Vector((0.10, 0.0, -1.0))
CLOSE = Vector((0.47, -0.30, 0.36))     # last camera offset from the hand; shot 2 starts here
# solved per joint so every finger wraps over the rail and touches it without sinking in
CURL = ((0.0, 0.10, 0.70), (0.15, 0.25, 0.60), (0.35, 0.15, 0.50), (0.35, 0.15, 0.40))


def touch_point():
    """Top of the rail under his palm (shared with shot 2)."""
    return Vector((DIST + 0.26, sets.RAIL_Y, sets.RAIL_Z + sets.RAIL_R))


def wrist_local():
    t = touch_point()
    return Vector((t.y - PATH_Y, -t.x, t.z)) + Vector((-0.070, 0.0408, 0.0229))


def rest_hand(J, frame, w):
    """Left hand lying relaxed on the rail (also used by shot 2)."""
    J.hand_aim("L", frame, w, FINGERS, PALM)
    J.fingers("L", frame, CURL, 0.12, spread=4)


def lights(sc, x=3.0):
    """Late-morning sun from the door side, shared by all corridor shots."""
    U.sun(sc, "key_sun", (52, 0, 28), strength=2.6, color="#FFF4DF")
    U.area_light(sc, "fill_front", (x + 3.5, -0.6, 2.2), (x, 1.0, 1.2), power=60, size=1.5, shadow=False)
    U.set_mood(sc, lit="#FFFAF0", shade="#EDF0FF")


def build():
    sc = U.new_scene(NAME, LENGTH, "#F7FAFB")
    sets.hospital(sc)
    lights(sc)

    J = anime.build(sc, "jake", "Jake", loc=(0, PATH_Y, 0), rot_z_deg=90)
    anime.stand(J, 1)
    J.walk(1, WALK_END, DIST, start_speed_ramp=1, stop_ramp=20, step=0.6)
    for s in ("L", "R"):
        J.fingers(s, 1, 0.22, 0.1)
    J.expression(1, "calm")
    J.expression(80, "calm")
    J.expression(98, "happy")
    J.blink(24, 0.06)
    J.blink(66, 0.06)

    # ---- reach for the rail with the LEFT hand (rail is on his left)
    w = wrist_local()
    J.ik("arm.L", 70, 0.0)
    J.hand_aim("L", 70, w + Vector((-0.10, 0.62, -0.10)), (0.1, -0.5, -0.9), (-1, 0, 0))
    J.hand_aim("L", 84, w + Vector((-0.05, 0.14, 0.13)), (0.35, -0.9, 0.15), (-0.2, 0, -1))
    J.ik("arm.L", 84, 1.0)
    J.fingers("L", 70, 0.2, 0.1)
    for f in (88, 94):                                # open hand until the palm is down, then the fingers close
        J.fingers("L", f, 0.0, 0.0, spread=5)
    rest_hand(J, 98, w)
    J.ink(84, 1.0)
    J.ink(112, 0.55)
    J.ctrl["elbow_pole.L"].location = (0.75, 0.55, 1.15)
    J.rot("chest", WALK_END, (2, 0, 0))
    J.rot("chest", 104, (6, 4, 5))                    # settles his weight on the rail
    J.hips(WALK_END + 1, (0, -DIST, -0.035), (2, 0, 0))
    J.hips(106, (0.03, -DIST, -0.045), (3, 0, 0))
    for f, r in ((1, (2, 0, 0)), (56, (2, 4, 0)), (74, (4, 10, 0)), (96, (16, 24, 4)), (LENGTH, (18, 26, 4))):
        J.rot("head", f, r)
    J.look(1, 0, 0)
    J.look(58, 2, 0)
    J.look(70, 9, 5)
    J.look(96, 7, 6)
    J.follow_through(1, LENGTH, lambda f: 2.2 * math.sin(f / 30 * 2 * math.pi * 1.45) if f < WALK_END else 0, 1.6)

    # ---- camera
    t = touch_point()
    cam, aim = U.camera(sc, "CAM_S01", lens=34, loc=(3.75, 0.02, 0.98), target=(0.6, 0.92, 1.18), dof_fstop=2.2)
    U.key(cam, "location", 1, (3.75, 0.02, 0.98), "SINE", "EASE_IN_OUT")
    U.key(aim, "location", 1, (0.45, 0.95, 1.20), "SINE", "EASE_IN_OUT")
    U.key(cam, "location", 84, (4.35, 0.12, 1.16), "QUART", "EASE_IN_OUT")
    U.key(aim, "location", 84, (DIST - 0.05, 1.0, 1.32), "QUART", "EASE_IN_OUT")
    U.key(cam, "location", 114, t + CLOSE * 1.09, "SINE", "EASE_OUT")
    U.key(aim, "location", 114, t + Vector((-0.02, 0.0, 0.02)), "SINE", "EASE_OUT")
    U.key(cam, "location", LENGTH, t + CLOSE)
    U.key(aim, "location", LENGTH, t + Vector((-0.02, 0.0, 0.02)))
    U.key(cam.data, "lens", 1, 34)
    U.key(cam.data, "lens", 84, 40, "QUART", "EASE_IN_OUT")
    U.key(cam.data, "lens", 114, 45)
    U.key(cam.data.dof, "aperture_fstop", 84, 2.2)
    U.key(cam.data.dof, "aperture_fstop", 114, 4.0)
    U.handheld(cam, 1, 84, amp=0.004, freq=0.35, seed=1)
    return sc
