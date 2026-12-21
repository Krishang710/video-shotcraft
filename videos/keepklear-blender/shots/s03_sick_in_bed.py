"""Shot 3 (7.5-11.0 s, 105 f): night. Jake lies sick in bed: flushed cheeks,
half-closed eyes, thermometer, sweat drop, cold towel on his forehead.

Camera: slow overhead 'God shot' that rotates ~25 degrees and rises (lonely,
heavy), a weak cough at f58, then a fast push into the glowing bedside lamp.
In-transition: dark match: shot 2 ends inside a dark germ, this opens dark.
Out-transition: PUSH INTO LIGHT: the lamp shade blooms to white and fills
the frame -> cut to shot 4's white set.
"""
import math

from mathutils import Vector

from kk import config as C, util as U, sets, jake, toon, props

NAME, LENGTH = "S03_SickInBed", 105
STILLS = [1, 45, 62, 98]


def build():
    sc = U.new_scene(NAME, LENGTH, "#141B33")
    B = sets.bedroom(sc)

    # Jake lying on his back, head on the pillow (root rotated -90 deg about X)
    J = jake.build(sc, "Jake", loc=(0, -0.72, 0.834))
    J.root.rotation_euler = (math.radians(-90), 0, 0)
    jake.stand(J, 1)
    for s, sx in (("L", 1), ("R", -1)):
        J.rot(f"upper_arm.{s}", 1, (0, 0, 4 * sx))
    J.rot("head", 1, (6, -16, 0))           # head rolled toward camera
    J.expression(1, "sick")
    # breathing: slow, heavy
    for f in range(1, LENGTH + 1, 24):
        J.rot("chest", f, (0, 0, 0))
        J.rot("chest", f + 12, (-3, 0, 0))
    # cough at f58: chin tucks, eyes squeeze, then sinks back
    J.rot("head", 54, (6, -16, 0))
    J.rot("head", 58, (22, -12, 0), "EXPO", "EASE_OUT")
    J.rot("head", 70, (6, -16, 0))
    J.expression(55, "sick")
    J.expression(58, "sneeze")
    J.expression(68, "sick")

    # props on the head: thermometer, cold towel, anime sweat drop (rest-pose space)
    HC = Vector((0, 0.004, 1.672))
    therm = U.mesh_object(sc, "thermometer", U.bm_limb(HC + Vector((0.01, -0.115, -0.077)),
                                                       HC + Vector((0.055, -0.2, -0.05)), 0.0055, 0.005),
                          toon.toon("TH_body", "#FFFFFF", "#C6CFDA", rim=0.2))
    toon.outline(therm, 0.0015)
    J.attach(therm, "head")
    tip = U.mesh_object(sc, "thermometer_tip", U.bm_sphere(0.0075, 10, 6), toon.flat("TH_red", "#E63946"))
    tip.location = HC + Vector((0.055, -0.2, -0.05))
    J.attach(tip, "head")
    towel = U.mesh_object(sc, "cold_towel", U.bm_transform(U.bm_box(0.15, 0.06, 0.022, 0.009), HC + Vector((0, -0.09, 0.075)),
                                                           (math.radians(-35), 0, 0)),
                          toon.toon("TH_towel", "#E6F4FF", "#A7C4E0", rim=0.2))
    toon.outline(towel, 0.002)
    U.subsurf(towel, 1, 2)
    J.attach(towel, "head")
    drop = U.mesh_object(sc, "sweat_drop", U.bm_transform(U.bm_sphere(0.012, 12, 8, (0.6, 0.35, 1.0)),
                                                          HC + Vector((-0.118, -0.04, 0.03))),
                         toon.flat("TH_sweat", "#9BD7F5", 1.2))
    toon.outline(drop, 0.0015)
    J.attach(drop, "head")
    U.key(drop, "location", 1, drop.location)
    U.key(drop, "location", 90, drop.location + Vector((0, 0, 0)))

    # lamp shade gets a keyable glow for the push-into-light transition
    mat, strength = props.keyable_emission("B_lamp_glow", "#FFF3DC", 1.4)
    shade = sc.objects["lamp_shade"]
    shade.data.materials[0] = mat
    U.key(strength, "default_value", 80, 1.4)
    U.key(strength, "default_value", LENGTH, 12.0, "EXPO", "EASE_IN")
    U.key(B["lamp"].data, "energy", 80, 60)
    U.key(B["lamp"].data, "energy", LENGTH, 400, "EXPO", "EASE_IN")

    # key light on his face (soft moonlight from the window side)
    U.area_light(sc, "face_key", (-0.9, 0.3, 1.8), (0, 0.95, 0.85), power=90, size=0.8, color="#B9CCFF")

    # camera: overhead, slow rotate + rise, then rush into the lamp
    head = Vector((0, 0.95, 0.86))
    cam, aim = U.camera(sc, "CAM_S03", lens=38, loc=(0.0, 0.0, 0.0), target=head, dof_fstop=2.8)
    for f, ang, h, r in ((1, -20, 1.25, 0.55), (60, -2, 1.55, 0.75), (78, 4, 1.6, 0.8)):
        a = math.radians(ang)
        U.key(cam, "location", f, head + Vector((r * math.sin(a), -r * math.cos(a), h)), "LINEAR" if f < 60 else "BEZIER")
    U.key(aim, "location", 1, head)
    U.key(aim, "location", 78, head + Vector((0.05, -0.05, 0)))
    lamp = Vector((1.25, 1.05, 0.92))
    U.key(aim, "location", 92, lamp, "EXPO", "EASE_IN_OUT")
    U.key(cam, "location", LENGTH, lamp + Vector((-0.12, -0.18, 0.06)), "EXPO", "EASE_IN")
    U.key(aim, "location", LENGTH, lamp)
    U.handheld(cam, 1, 78, amp=0.004, freq=0.3, seed=3)
    return sc
