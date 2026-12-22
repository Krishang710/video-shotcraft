"""Shot 2 (4.0-7.5 s, 105 f): macro world, ~42x closer. The rail is a steel
hill and Jake's own hand is a giant. Bacteria pop up around his fingers and
leap onto his skin as he lifts his hand and looks at his palm.

In-transition: match cut from shot 1 (same hand, same pose, same angle).
Out-transition: camera dives into a germ sitting on his palm until its dark
body fills the frame -> hard cut to the dark bedroom (shot 3).
"""
import math
import random

import bmesh
from mathutils import Euler, Vector

from kk import config as C, util as U, sets, anime, props, toon
from shots import s01_hospital as s01

NAME, LENGTH = "S02_Contamination", 105
STILLS = [1, 30, 56, 78, 100]

K = 1.0 / sets.RAIL_R        # rail radius becomes 1 unit; rail axis is the world X axis


def macro(p):
    """Corridor position (metres) -> macro world."""
    return (Vector(p) - s01.touch_point()) * K + Vector((0, 0, 1.0))


def rail_n(theta_deg):
    t = math.radians(theta_deg)
    return Vector((0, math.sin(t), math.cos(t)))


def build():
    sc = U.new_scene(NAME, LENGTH, "#EAF3F6")
    sc.eevee.use_raytracing = False
    col = U.collection(sc, "MACRO")
    rnd = random.Random(7)
    U.sun(sc, "key_sun", (52, 0, 28), strength=2.6, color="#FFF4DF")
    fill = U.sun(sc, "palm_fill", (75, 0, 55), strength=0.0, color="#FFFFFF")     # opens up the palm once it turns
    fill.data.use_shadow = False
    U.key(fill.data, "energy", 56, 0.0)
    U.key(fill.data, "energy", 74, 2.6)
    U.set_mood(sc, lit="#FFFAF0", shade="#EDF0FF", frame=1)
    U.set_mood(sc, lit="#FFFAF0", shade="#EDF0FF", frame=34)
    U.set_mood(sc, lit="#EAF2E2", shade="#B9A6E0", frame=70)      # the light turns sickly

    # ---- set: rail, bumper and wall at macro scale (same colours as the corridor)
    rail = U.mesh_object(sc, "RAIL_MACRO", U.bm_transform(U.bm_cylinder(1.0, 160, 160), (0, 0, 0),
                                                          (0, math.radians(90), 0)), sets._rail_steel(), col=col)
    toon.outline(rail, 0.045, "#3F4C6B")
    wy = (sets.WALL_Y - sets.RAIL_Y) * K
    m_wall = toon.toon("H_wall", "#FBF7EF", "#C3CDE4", rim=0.0, threshold=0.14, grad=(0.9, 2.9, "#DCE9F2"), wash=0.05)
    z = lambda h: (h - sets.RAIL_Z - sets.RAIL_R) * K + 1.0
    for name, z0, z1, y, mat in (
            ("wall_up", 1.05, 2.2, wy, m_wall),
            ("wall_trim", 1.012, 1.05, wy - 0.4, toon.flat("MX_trim", "#6FB7B5")),
            ("wall_band", 0.2, 1.012, wy - 0.2, toon.flat("MX_band", "#A9DDD6")),
            ("bumper", 0.835, 0.985, wy - 1.2, toon.toon("H_bumper", "#FFFFFF", "#C4D0E2", rim=0.0, threshold=0.2))):
        ob = U.mesh_object(sc, name, U.bm_transform(U.bm_box(220, 0.4, z(z1) - z(z0), 0.15), (0, y, (z(z0) + z(z1)) / 2)), mat,
                           col=col)
    # ---- Jake, giant, holding exactly the pose shot 1 ended on
    J = anime.build(sc, "jake", "Jake")
    J.root.scale = (K, K, K)
    J.root.rotation_euler = (0, 0, math.radians(90))
    J.root.location = macro((0, s01.PATH_Y, 0))
    me = J.parts["Body"].data                     # close the UV seams, or smoothing opens cracks in the skin
    bm = bmesh.new()
    bm.from_mesh(me)
    skin = me.materials.find(J.mats["body"].name)
    bmesh.ops.remove_doubles(bm, verts=list({v for f in bm.faces if f.material_index == skin for v in f.verts}), dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    for ob in J.parts.values():
        U.subsurf(ob, 1, 1)
        ob.modifiers.move(len(ob.modifiers) - 1, 1)        # smooth after posing, before the ink line
    anime.stand(J, 1)
    J.hips(1, (0.03, -s01.DIST, -0.045), (3, 0, 0))
    J.rot("chest", 1, (6, 4, 5))
    J.ctrl["elbow_pole.L"].location = (0.75, 0.55, 1.15)
    J.ik("arm.L", 1, 1.0)
    J.ink(1, 0.5)
    w = s01.wrist_local()
    s01.rest_hand(J, 1, w)
    s01.rest_hand(J, 44, w)
    J.hand_aim("L", 58, w + Vector((-0.02, 0.01, 0.075)), (0.55, -0.65, 0.45), (-0.45, -0.35, -0.8))
    J.fingers("L", 58, 0.22, 0.05, spread=5)
    up = w + Vector((-0.03, -0.12, 0.075))
    J.hand_aim("L", 74, up, (0.25, -0.12, 1.0), (-0.62, -0.78, 0.12), "BEZIER")
    J.fingers("L", 74, 0.10, -0.1, spread=7)
    J.hand_aim("L", LENGTH, up + Vector((0, 0, 0.006)), (0.22, -0.10, 1.0), (-0.64, -0.76, 0.14))
    J.fingers("L", LENGTH, 0.16, 0.0, spread=6)

    # ---- bacteria on the rail: pop up in a ripple outward from the hand
    kinds = ["rod", "rod", "coccus", "pink"]
    for i in range(40):
        x, th = rnd.uniform(-6.5, 5.5), rnd.uniform(-78, 25)
        if -2.6 < x < 1.6 and th > -42:            # keep the contact zone readable
            x += 4.2 * (1 if x > -0.5 else -1)
        n = rail_n(th)
        size = rnd.uniform(0.34, 0.56)
        q = Vector((0, 0, 1)).rotation_difference(n)
        e = (q @ Euler((0, 0, rnd.uniform(-0.9, 0.9))).to_quaternion()).to_euler()
        g = props.germ(sc, rnd.choice(kinds), f"germ_{i:02d}", Vector((x, 0, 0)) + n * (1 + size * 0.22), size, e, col=col,
                       seed=i)
        f = 10 + int(abs(x) * 3.2) + rnd.randint(0, 4)
        U.show(g, f)
        U.key(g, "scale", f, (0.01,) * 3, "BACK", "EASE_OUT")
        U.key(g, "scale", f + 9, (size,) * 3)

    # ---- jumpers: hop from the rail onto the palm side of the hand
    spots = [("index1.L", 0.6), ("middle1.L", 0.7), ("ring1.L", 0.5), ("little1.L", 0.6), ("index2.L", 0.6),
             ("middle2.L", 0.5), ("ring2.L", 0.7), ("index3.L", 0.4), ("middle3.L", 0.5), ("PALM", (0.012, 0.052)),
             ("PALM", (-0.018, 0.056)), ("PALM", (0.020, 0.074)), ("PALM", (0.002, 0.062)), ("PALM", (-0.012, 0.078))]
    B = J.rig.data.bones
    hrest = B["hand.L"].matrix_local
    fdir = (B["middle1.L"].head_local - B["hand.L"].head_local).normalized()
    pdir = Vector((-1, 0, 0))
    pdir = (pdir - fdir * pdir.dot(fdir)).normalized()
    across = fdir.cross(pdir)
    jumpers = []
    for i, (bone, at) in enumerate(spots):
        size = rnd.uniform(0.30, 0.42)
        if bone == "PALM":
            bone, local = "hand.L", fdir * at[1] + across * at[0] + pdir * 0.0235
            normal = pdir
        else:
            local = Vector((0, B[bone].length * at, 0.0095))
            normal = Vector((0, 0, 1))
        th = rnd.uniform(-70, -20)
        x = -2.3 + 3.4 * (i / len(spots)) + rnd.uniform(-0.3, 0.3)
        n = rail_n(th)
        g = props.germ(sc, ("rod", "coccus", "rod", "pink")[i % 4], f"jumper_{i:02d}", (0, 0, 0), size, col=col, seed=100 + i,
                       wiggle=False)
        f = 8 + i
        U.show(g, f)
        U.key(g, "scale", f, (0.01,) * 3, "BACK", "EASE_OUT")
        U.key(g, "scale", f + 9, (size,) * 3)
        jumpers.append(dict(g=g, bone=bone, local=local, normal=normal, size=size, fj=48 + rnd.randint(0, 11),
                            start=Vector((x, 0, 0)) + n * (1 + size * 0.2), n0=n, tw=rnd.uniform(-0.6, 0.6)))

    heavy = list(J.parts.values())
    for ob in heavy:                 # only the bones matter while baking
        ob.hide_viewport = True
    for f in range(1, LENGTH + 1):
        sc.frame_set(f)
        mats = {}
        for j in jumpers:
            if j["bone"] not in mats:
                mats[j["bone"]] = J.bone_world(sc, j["bone"])
            m = mats[j["bone"]]
            nrm = (m.to_3x3() @ j["normal"]).normalized()
            land = m @ j["local"] + nrm * j["size"] * 0.24
            t = (f - j["fj"]) / 10.0
            s = U.smoothstep(max(0.0, min(1.0, t)))
            pos = j["start"].lerp(land, s) + Vector((0, -0.6, 1.0)) * math.sin(math.pi * max(0, min(1, t))) * 0.8
            n = j["n0"].lerp(nrm, s).normalized()
            # stand up along the surface normal, face the viewer
            q = Vector((0, 0, 1)).rotation_difference(n) @ Euler(
                (0, 0, j["tw"] + 0.10 * math.sin(f * 0.6 + j["tw"] * 9))).to_quaternion()
            U.key(j["g"], "location", f, pos, "LINEAR")
            U.key(j["g"], "rotation_euler", f, q.to_euler("XYZ", j["g"].rotation_euler), "LINEAR")

    for ob in heavy:
        ob.hide_viewport = False

    # ---- camera: starts on shot 1's last framing, dives in, follows the hand up, then into a germ
    t = s01.touch_point()
    cam, aim = U.camera(sc, "CAM_S02", lens=45, loc=(0, 0, 0), target=(0, 0, 0), dof_fstop=0.12)
    c0, a0 = macro(t + s01.CLOSE), macro(t + Vector((-0.02, 0, 0.02)))
    U.key(cam, "location", 1, c0, "EXPO", "EASE_OUT")
    U.key(aim, "location", 1, a0, "EXPO", "EASE_OUT")
    U.key(cam, "location", 22, (7.4, -5.6, 6.6), "SINE", "EASE_IN_OUT")
    U.key(aim, "location", 22, (0.6, 0.0, 1.0), "SINE", "EASE_IN_OUT")
    U.key(cam, "location", 46, (6.8, -6.0, 5.6), "SINE", "EASE_IN_OUT")
    U.key(aim, "location", 46, (0.5, 0.0, 1.3), "SINE", "EASE_IN_OUT")
    hero = jumpers[12]["g"]
    palm = U.world_matrix(sc, hero, 78).translation
    U.key(cam, "location", 78, palm + Vector((0.80, -0.58, 0.14)) * 11.5, "EXPO", "EASE_IN")
    U.key(aim, "location", 78, palm + Vector((0.0, -0.6, 1.3)), "SINE", "EASE_IN")
    end = U.world_matrix(sc, hero, LENGTH).translation
    U.key(aim, "location", 98, end)
    U.key(aim, "location", LENGTH, end)
    U.key(cam, "location", LENGTH, end + Vector((0.80, -0.58, 0.14)) * 0.36)
    U.key(cam.data.dof, "aperture_fstop", 1, 0.12)
    U.key(cam.data.dof, "aperture_fstop", 90, 0.12)
    U.key(cam.data.dof, "aperture_fstop", LENGTH, 0.5)
    U.handheld(cam, 14, 76, amp=0.05, freq=0.5, seed=2)

    # drifting motes
    m_mote = toon.flat("M_mote", "#FFFFFF", 1.2, alpha=0.55)
    for i in range(36):
        p = Vector((rnd.uniform(-7, 5), rnd.uniform(-6, 2), rnd.uniform(0.5, 8)))
        s = U.mesh_object(sc, f"mote_{i}", U.bm_sphere(rnd.uniform(0.02, 0.07), 10, 6), m_mote, col=col)
        U.key(s, "location", 1, p, "LINEAR")
        U.key(s, "location", LENGTH, p + Vector((rnd.uniform(-0.6, 0.6), 0.3, rnd.uniform(0.3, 1.0))), "LINEAR")
    sc.frame_set(1)
    return sc
