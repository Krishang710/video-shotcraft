"""Shot 3 (7.5-11.0 s, 105 f): night. Jake lies sick in bed: flushed cheeks,
half-closed eyes, thermometer, folded wet towel, sweat drops.

Camera: slow overhead shot that turns and rises (lonely, heavy), a weak cough
at f58, then a fast push into the glowing bedside lamp.
In-transition: dark match from inside the germ. Out-transition: PUSH INTO
LIGHT: the lamp blooms to white and fills the frame -> shot 4's white set.
"""
import math

import bmesh
from mathutils import Vector

from kk import config as C, util as U, sets, anime, toon, props

NAME, LENGTH = "S03_SickInBed", 105
STILLS = [1, 45, 60, 88, 100]


def _towel(sc):
    """Folded wet towel curved over the forehead (character space)."""
    bm = bmesh.new()
    cols, rows = 24, 5
    grid = []
    for side in (0, 1):
        layer = []
        for j in range(rows + 1):
            row = []
            for i in range(cols + 1):
                a = math.radians(-46 + 92 * i / cols)
                v = j / rows
                edge = min(1.0, 4 * min(i / cols, 1 - i / cols), 4 * min(v, 1 - v)) ** 0.5
                r = 0.152 + (0.021 + 0.007 * edge + 0.009 * (1 - v) ** 2 if side else -0.004) + 0.0012 * math.sin(i * 1.7 + j)
                row.append(bm.verts.new((r * math.sin(a) * 0.93, 0.006 - r * math.cos(a), 0.056 * (v - 0.5) + 0.02 * v)))
            layer.append(row)
        grid.append(layer)
    for side, layer in enumerate(grid):
        for j in range(rows):
            for i in range(cols):
                q = (layer[j][i], layer[j][i + 1], layer[j + 1][i + 1], layer[j + 1][i])
                face = bm.faces.new(q if side else tuple(reversed(q)))
                if side and i in (2, 4, cols - 5, cols - 3):      # woven stripes near both ends
                    face.material_index = 1
    a, b = grid
    for i in range(cols):
        bm.faces.new((a[0][i], a[0][i + 1], b[0][i + 1], b[0][i]))
        bm.faces.new((b[rows][i], b[rows][i + 1], a[rows][i + 1], a[rows][i]))
    for j in range(rows):
        bm.faces.new((b[j][0], b[j + 1][0], a[j + 1][0], a[j][0]))
        bm.faces.new((a[j][cols], a[j + 1][cols], b[j + 1][cols], b[j][cols]))
    bm.normal_update()
    ob = U.mesh_object(sc, "cold_towel", bm, toon.toon("TH_towel", "#EAF6FF", "#9DB9E6", rim=0.0, threshold=0.2))
    ob.data.materials.append(toon.toon("TH_stripe", "#8CC4F2", "#6C93D6", rim=0.0, threshold=0.2))
    U.subsurf(ob, 1, 1)
    toon.outline(ob, 0.0018, "#3C4D7A")
    return ob


def build():
    sc = U.new_scene(NAME, LENGTH, "#141B33")
    B = sets.bedroom(sc)
    U.set_mood(sc, lit="#B4BDF6", shade="#666CC4")

    J = anime.build(sc, "jake", "Jake", loc=(0, -0.70, 0.86))
    J.root.rotation_euler = (math.radians(-90), 0, 0)          # on his back, head on the pillow
    anime.stand(J, 1)
    J.rot("upper_arm.L", 1, (0, 0, 6))
    J.rot("upper_arm.R", 1, (0, 0, -6))
    J.expression(1, "sick")
    J.look(1, -3, 2)
    J.rot("neck", 1, (4, 0, 0))
    J.rot("head", 1, (6, -14, 6))                              # head rolled toward the lamp side
    for f in range(1, LENGTH + 1, 22):                         # slow, heavy breathing
        J.rot("chest", f, (0, 0, 0))
        J.rot("chest", f + 11, (-3, 0, 0))
        J.shape("MTH_A", f, 0.12)
        J.shape("MTH_A", f + 11, 0.30)
    J.blink(24, 0.42)
    J.rot("head", 52, (6, -14, 6))
    J.expression(53, "sick")
    J.expression(57, "cough", "EXPO", "EASE_OUT")
    J.rot("head", 57, (24, -10, 4), "EXPO", "EASE_OUT")
    J.rot("head", 61, (15, -11, 4))
    J.rot("head", 64, (23, -10, 4))
    J.expression(66, "cough")
    J.expression(76, "sick")
    J.rot("head", 78, (6, -14, 6))
    J.follow_through(1, LENGTH, lambda f: 0, 1.0, sway=0.3)

    # props on the head (character space): towel, thermometer, sweat
    hz = J.head_rest.z
    tw = _towel(sc)
    tw.location = (0, 0.006, hz + 0.118)
    J.attach(tw, "head")
    lip = J.mouth_rest + Vector((0.012, 0.004, 0.0))
    tip = lip + Vector((0.062, -0.075, -0.016))
    th = U.mesh_object(sc, "thermometer", U.bm_limb(lip, tip, 0.0046, 0.0052), toon.toon("TH_body", "#FFFFFF", "#AEBBE0", rim=0.0,
                                                                                       threshold=0.2))
    toon.outline(th, 0.0012, "#3C4D7A")
    J.attach(th, "head")
    d = (tip - lip)
    win = U.mesh_object(sc, "thermo_window", U.bm_limb(lip + d * 0.45, lip + d * 0.8, 0.0056, 0.0058), toon.flat("TH_red", "#F0524C", 1.3))
    J.attach(win, "head")
    m_sweat = toon.toon("TH_sweat", "#CFF0FF", "#86C4F0", rim=0.0, threshold=0.2)
    for i, (x, y, z, f0) in enumerate(((0.074, -0.082, 0.035, 1), (-0.078, -0.078, 0.050, 20), (0.062, -0.098, 0.000, 44))):
        bm = U.bm_sphere(0.0065, 14, 10, (0.85, 0.6, 1.0))
        for v in bm.verts:
            if v.co.z > 0:
                v.co.z *= 1.9
                v.co.x *= max(0.15, 1 - v.co.z * 65)
        drop = U.mesh_object(sc, f"sweat_{i}", bm, m_sweat)
        toon.outline(drop, 0.0009, "#3C6EA8")
        J.attach(drop, "head")
        p = Vector((x, y, hz + z))
        U.key(drop, "location", f0, p, "SINE", "EASE_IN")
        U.key(drop, "location", f0 + 55, p + Vector((x * 0.14, 0.012, -0.030)))
        U.key(drop, "scale", f0, (0, 0, 0))
        U.key(drop, "scale", f0 + 10, (1, 1, 1))

    # lamp shade: keyable glow for the push-into-light transition
    mat, strength = props.keyable_emission("B_lamp_glow", "#FFE3AE", 1.15)
    sc.objects["lamp_shade"].data.materials[0] = mat
    lamp = Vector((1.25, 1.05, 0.95))
    U.area_light(sc, "face_key", (-1.2, 0.2, 2.2), (0, 0.9, 0.9), power=70, size=0.6, color="#C9D6FF")

    # camera
    head = U.world_matrix(sc, J.root, 1) @ Vector((0, -0.05, hz + 0.06))
    cam, aim = U.camera(sc, "CAM_S03", lens=42, loc=(0, 0, 0), target=head, dof_fstop=2.8)
    for f, ang, h, r, itp in ((1, -26, 0.92, 0.42, "LINEAR"), (62, -4, 1.22, 0.62, "BEZIER"), (80, 2, 1.32, 0.68, "EXPO")):
        a = math.radians(ang)
        U.key(cam, "location", f, head + Vector((r * math.sin(a), -r * math.cos(a), h)), itp, "EASE_IN" if f == 80 else "AUTO")
    U.key(aim, "location", 1, head + Vector((0, -0.02, 0)))
    U.key(aim, "location", 76, head + Vector((0.06, -0.05, 0)), "SINE", "EASE_IN_OUT")
    U.key(aim, "location", 93, lamp)
    U.key(aim, "location", LENGTH, lamp)
    U.key(cam, "location", LENGTH, lamp + Vector((-0.10, -0.16, 0.22)))
    U.key(strength, "default_value", 82, 1.15)
    U.key(strength, "default_value", LENGTH, 9.0, "EXPO", "EASE_IN")
    h = props.halo(sc, "lamp_halo", lamp, 1.5, "#FFB060", 0.50, face=cam)
    lv = h.active_material.node_tree.nodes["LEVEL"].outputs[0]
    U.key(lv, "default_value", 82, 0.55)
    U.key(lv, "default_value", LENGTH, 3.0, "EXPO", "EASE_IN")
    U.handheld(cam, 1, 78, amp=0.003, freq=0.3, seed=3)
    return sc
