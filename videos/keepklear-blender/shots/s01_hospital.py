"""Shot 1 (0.0-4.0 s, 120 f): Jake walks the hospital corridor and rests his
hand on the metal handrail.

Camera: low 3/4 front tracking shot (30 mm) that drifts back with him, then
a fast push-in (30 -> 55 mm) that lands on his hand on the rail at f120.
Out-transition: MATCH CUT on the hand contact -> shot 2 opens on the same
framing at macro scale.
"""
import math

from kk import config as C, util as U, sets, jake, toon

NAME, LENGTH = "S01_Hospital", 120
STILLS = [1, 60, 100, 120]

WALK_END = 92
DIST = 1.24 * 2.55          # whole strides -> both feet planted when he stops
START_X = 0.0
PATH_Y = 1.0                 # walking line (rail at y=1.32)


def touch_point():
    """World position of the palm on the rail (shared with shot 2's framing)."""
    return (START_X + DIST + 0.16, sets.RAIL_Y, sets.RAIL_Z + sets.RAIL_R)


def build():
    sc = U.new_scene(NAME, LENGTH, "#F7FAFB")
    H = sets.hospital(sc)
    U.sun(sc, "key_sun", (55, 0, 120), strength=2.2, color="#FFF8EE")
    U.area_light(sc, "char_key", (6.0, -0.6, 2.4), (3.0, 1.0, 1.2), power=500, size=1.5, color="#FFFFFF")
    U.area_light(sc, "rim_rail", (1.0, 1.25, 2.2), (3.0, 1.0, 1.4), power=250, size=0.8, color="#CFEFFF")

    J = jake.build(sc, "Jake", loc=(START_X, PATH_Y, 0), rot_z_deg=90)
    jake.stand(J, 1)
    J.walk(1, WALK_END, DIST, start_speed_ramp=1, stop_ramp=22)
    J.expression(1, "neutral")
    J.expression(70, "neutral")
    J.expression(96, "happy")   # small relieved half-smile as he steadies himself
    J.expression(118, "neutral")

    # ---- reach for the rail with the LEFT hand (rail is on his left)
    tx, ty, tz = touch_point()
    local = (ty - PATH_Y, -(tx - START_X), tz + 0.045)  # root space: x=left, -y=forward
    J.place("hand_IK.L", 84, (0.30, -(DIST - 0.25), 1.02))
    J.place("hand_IK.L", 98, local)
    J.place("hand_IK.L", 120, local)
    J.ik("arm.L", 82, 0.0)
    J.ik("arm.L", 96, 1.0)
    J.rot("hand.L", 84, (0, 0, 0))
    J.rot("hand.L", 98, (-35, 0, -55))       # palm turns down onto the rail
    J.rot("chest", WALK_END, (4, 0, 0))
    J.rot("chest", 104, (6, 0, -6))          # leans into the rail
    J.rot("head", 80, (0, 0, 0))
    J.rot("head", 100, (14, 18, 0))          # glances at his hand
    J.rot("head", 120, (16, 20, 0))
    J.ctrl["elbow_pole.L"].location = (0.6, 0.6, 1.1)

    # ---- camera
    cam, aim = U.camera(sc, "CAM_S01", lens=30, loc=(5.2, 0.15, 0.72), target=(1.2, 0.9, 1.2), dof_fstop=4.0)
    U.key(cam, "location", 1, (5.2, 0.15, 0.72))
    U.key(aim, "location", 1, (1.2, 0.9, 1.2))
    U.key(cam, "location", 78, (5.55, 0.2, 0.85))
    U.key(aim, "location", 78, (2.75, 0.95, 1.15))
    U.key(cam, "location", 120, (tx + 0.52, 0.78, 1.12), "EXPO", "EASE_IN_OUT")
    U.key(aim, "location", 120, (tx - 0.02, ty, tz), "EXPO", "EASE_IN_OUT")
    U.key(cam.data, "lens", 1, 30)
    U.key(cam.data, "lens", 84, 30, "EXPO", "EASE_IN_OUT")
    U.key(cam.data, "lens", 120, 55)
    U.key(cam.data.dof, "aperture_fstop", 84, 4.0)
    U.key(cam.data.dof, "aperture_fstop", 120, 2.0)
    U.handheld(cam, 1, 80, amp=0.006, freq=0.4, seed=1)
    return sc
