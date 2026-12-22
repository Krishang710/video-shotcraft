"""Jake: the hero character, built procedurally so he is identical in every shot.

This is a production-ready *proxy*: a real armature (FK spine/head, IK legs,
switchable IK arms) carrying rigid cel-shaded parts. It renders the whole
spot end to end today. To upgrade to a sculpted/VRoid character later, keep
the same bone names (see BONES) and parent the new skinned mesh to the rig;
every shot's animation keeps working. See PRODUCTION_PLAN.md, "Character".

Orientation: built facing -Y, feet on Z=0. Place him with the returned root
empty (location / rotation_euler); all controls live under that root.
"""
import math

import bpy
from mathutils import Vector

from . import config as C
from . import toon
from .util import (bm_cylinder, bm_limb, bm_capsule, bm_sphere, bm_cone, bm_torus, bm_box, bm_transform,
                   mesh_object, empty, set_parent_keep, subsurf, key, link, smoothstep)

L, R = 1, -1  # x sign of the character's left/right (he faces -Y, so his left is +X)

BONES = {
    # name: (head, tail, parent)
    "spine":  ((0, 0, 0.98), (0, 0, 1.20), None),
    "chest":  ((0, 0, 1.20), (0, 0, 1.44), "spine"),
    "neck":   ((0, 0, 1.44), (0, 0, 1.54), "chest"),
    "head":   ((0, 0, 1.54), (0, 0, 1.82), "neck"),
    "pelvis": ((0, 0, 0.98), (0, 0, 0.86), None),
}
for side, sx in (("L", L), ("R", R)):
    BONES.update({
        f"shoulder.{side}":  ((0.04 * sx, 0, 1.39), (0.18 * sx, 0.005, 1.39), "chest"),
        f"upper_arm.{side}": ((0.18 * sx, 0.005, 1.39), (0.205 * sx, 0.035, 1.13), f"shoulder.{side}"),
        f"forearm.{side}":   ((0.205 * sx, 0.035, 1.13), (0.222 * sx, 0.0, 0.895), f"upper_arm.{side}"),
        f"hand.{side}":      ((0.222 * sx, 0.0, 0.895), (0.226 * sx, -0.008, 0.79), f"forearm.{side}"),
        f"thigh.{side}":     ((0.095 * sx, 0, 0.93), (0.095 * sx, -0.03, 0.51), "pelvis"),
        f"shin.{side}":      ((0.095 * sx, -0.03, 0.51), (0.095 * sx, 0, 0.085), f"thigh.{side}"),
    })


def props_append(dst, src):
    """Merge bmesh src into dst (frees src)."""
    me = bpy.data.meshes.new("_tmp")
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


class Character:
    """Handle returned by build(): rig, controls, expression parts."""

    def __init__(self):
        self.root = None
        self.rig = None
        self.ctrl = {}      # IK targets/poles (empties)
        self.parts = {}     # mesh parts by name
        self.mats = {}
        self.look = None

    # ------------------------------------------------ attachments
    def attach(self, ob, bone):
        """Parent an object built in rest-pose character space to a bone."""
        ob.parent = self.rig
        ob.parent_type = "BONE"
        ob.parent_bone = bone
        b = self.rig.data.bones[bone]
        m = b.matrix_local.copy()
        m.translation = b.tail_local
        ob.matrix_parent_inverse = m.inverted()
        return ob

    # ------------------------------------------------ posing helpers
    def pb(self, bone):
        return self.rig.pose.bones[bone]

    def rot(self, bone, frame, deg, interp="BEZIER", easing="AUTO"):
        """Key a pose bone rotation in degrees (x = bend forward for spine/head,
        x = swing back for arms/legs, y = twist, z = side bend)."""
        p = self.pb(bone)
        key(p, "rotation_euler", frame, tuple(math.radians(a) for a in deg), interp, easing)

    def ik(self, limb, frame, influence, interp="BEZIER"):
        """Blend an arm between FK (0) and IK (1). limb: 'arm.L', 'arm.R'."""
        side = limb.split(".")[1]
        con = self.pb(f"forearm.{side}").constraints["IK"]
        key(con, "influence", frame, influence, interp)

    def place(self, ctrl, frame, loc, interp="BEZIER"):
        """Key an IK control position, in the root's space (metres)."""
        key(self.ctrl[ctrl], "location", frame, Vector(loc), interp)

    def hips(self, frame, loc=None, rot=None, interp="BEZIER"):
        """The rig object is the hips/root motion (relative to rest pose)."""
        if loc is not None:
            key(self.rig, "location", frame, Vector(loc), interp)
        if rot is not None:
            key(self.rig, "rotation_euler", frame, tuple(math.radians(a) for a in rot), interp)

    def expression(self, frame, name, interp="BEZIER"):
        """Preset facial expressions, keyed on the face parts' scale/visibility."""
        P = self.parts
        presets = {
            # eye_open, brow_raise, mouth (w, h), blush
            "neutral":  (1.00, 0.000, (1.0, 1.0), 0.0),
            "happy":    (0.85, 0.006, (1.4, 1.6), 0.0),
            "sick":     (0.40, -0.006, (0.8, 0.6), 1.0),
            "inhale":   (0.55, 0.010, (0.9, 1.8), 0.0),
            "sneeze":   (0.05, -0.008, (1.3, 2.4), 0.0),
            "surprise": (1.20, 0.012, (0.9, 2.2), 0.0),
        }
        eo, br, (mw, mh), blush = presets[name]
        for s in ("L", "R"):
            e = P[f"eye.{s}"]
            key(e, "scale", frame, (e["base_scale"][0], e["base_scale"][1], e["base_scale"][2] * eo), interp)
            hl = P[f"eye_hl.{s}"]
            key(hl, "scale", frame, (hl["base_scale"][0], hl["base_scale"][1], hl["base_scale"][2] * max(eo, 0.01)), interp)
            b = P[f"brow.{s}"]
            key(b, "location", frame, Vector(b["base_loc"]) + Vector((0, 0, br)), interp)
            for extra in (f"pupil.{s}", f"eye_hl2.{s}", f"sclera.{s}"):
                ob = P[extra]
                key(ob, "scale", frame, (1, 1, max(eo, 0.01)), interp)
            bl = P[f"blush.{s}"]
            key(bl, "scale", frame, (blush, blush, blush), interp)
        gl = 1.0 if name == "sick" else 0.0
        for i in range(6):
            key(P[f"gloom{i}"], "scale", frame, (gl, gl, gl), interp)
        m = P["mouth"]
        key(m, "scale", frame, (m["base_scale"][0] * mw, m["base_scale"][1], m["base_scale"][2] * mh), interp)

    # ------------------------------------------------ procedural walk
    def walk(self, f0, f1, dist, start_speed_ramp=6, stop_ramp=10, step=0.62, lift=0.09,
             arm_swing=18.0, bob=0.022, ease=True):
        """Walk forward (root -Y) `dist` metres between frames f0..f1 with
        planted feet. Writes keys every frame for feet, hips and arms."""
        n = f1 - f0
        stride = 2 * step

        def travelled(f):
            t = (f - f0) / n
            if not ease:
                return dist * t
            # gentle accel/decel so feet don't slide at the ends
            a, b = start_speed_ramp / n, stop_ramp / n
            v = 1.0 / (1 - a / 2 - b / 2)
            if t < a:
                return dist * v * t * t / (2 * a)
            if t > 1 - b:
                return dist * (1 - v * (1 - t) ** 2 / (2 * b))
            return dist * v * (t - a / 2)

        foot_x = {"L": 0.10, "R": -0.10}
        offs = {"L": 0.0, "R": 0.5}
        for f in range(f0, f1 + 1):
            s = travelled(f)
            for side in ("L", "R"):
                u = s / stride + offs[side]
                k = math.floor(u)
                p = u - k
                plant = lambda kk: (kk + 0.3 - offs[side]) * stride
                if p < 0.6:
                    y, z = plant(k), 0.0
                    pitch = 0.0
                else:
                    w = smoothstep((p - 0.6) / 0.4)
                    y = plant(k) + (plant(k + 1) - plant(k)) * w
                    z = lift * math.sin(math.pi * w)
                    pitch = -25 * math.sin(math.pi * w)
                key(self.ctrl[f"foot_IK.{side}"], "location", f, (foot_x[side], -y, 0.085 + z), "LINEAR")
                key(self.ctrl[f"foot_IK.{side}"], "rotation_euler", f, (math.radians(pitch), 0, 0), "LINEAR")
            phase = 2 * math.pi * s / stride
            self.hips(f, loc=(0.025 * math.sin(phase), -s, -bob * 0.5 + bob * math.cos(2 * phase) * 0.5 - 0.01),
                      rot=(0, 3 * math.sin(phase), -4 * math.sin(phase)), interp="LINEAR")
            sw = arm_swing * math.sin(phase)
            self.rot("upper_arm.L", f, (-sw, 0, -6), "LINEAR")
            self.rot("upper_arm.R", f, (sw, 0, 6), "LINEAR")
            self.rot("forearm.L", f, (-12 - max(0, -sw) * 0.6, 0, 0), "LINEAR")
            self.rot("forearm.R", f, (-12 - max(0, sw) * 0.6, 0, 0), "LINEAR")
            self.rot("chest", f, (4, 5 * math.sin(phase), 0), "LINEAR")
        return travelled


# ====================================================================== builder
def _mats(look):
    t = toon.toon
    return {
        "skin": t("JK_skin_" + look["skin"], look["skin"], look["skin_shade"], rim=0.18, rim_color="#FFE6D8",
                  threshold=0.22),
        "hair": t("JK_hair_" + look["hair"], look["hair"], look["hair_shade"], rim=0.3, spec=0.5, spec_size=0.55),
        "hoodie": t("JK_hood_" + look["hoodie"], look["hoodie"], look["hoodie_shade"], rim=0.25),
        "tee": t("JK_tee", look["tee"], "#C9CED6", rim=0.2),
        "jeans": t("JK_jeans_" + look["jeans"], look["jeans"], look["jeans_shade"], rim=0.25),
        "shoes": t("JK_shoes", look["shoes"], "#C8CDD6", rim=0.2),
        "sole": t("JK_sole", look["shoe_sole"], "#3A4049", rim=0.0),
        "eye": toon.flat("JK_eye_" + look["eyes"], look["eyes"]),
        "eye_white": toon.flat("JK_eye_white", "#FFFFFF"),
        "lash": toon.flat("JK_lash", "#2A1B14"),
        "mouth": toon.flat("JK_mouth", "#8E3B3B"),
        "blush": toon.flat("JK_blush", "#F08A8A", alpha=0.75),
        "brow": toon.flat("JK_brow_" + look["hair"], look["hair_shade"]),
        "jeans_light": t("JK_jeans_roll_" + look["jeans"], "#5B77A3", look["jeans"], rim=0.2),
        "stripe": toon.flat("JK_stripe", C.PALETTE["kk_blue"]),
        "watch": toon.flat("JK_watch", "#E8F4FA"),
    }


def _make_rig(sc, name, root):
    arm = bpy.data.armatures.new(name + "_rig")
    arm.display_type = "STICK"
    rig = bpy.data.objects.new(name + "_rig", arm)
    rig.parent = root
    link(sc, rig)
    vl = sc.view_layers[0]
    vl.objects.active = rig
    # Edit-mode bone creation needs the rig's scene in context (works headless too).
    with bpy.context.temp_override(scene=sc, view_layer=vl, active_object=rig, object=rig,
                                   selected_objects=[rig], selected_editable_objects=[rig]):
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.edit_bones
        for bname, (h, t, parent) in BONES.items():
            b = eb.new(bname)
            b.head, b.tail = h, t
            b.roll = 0.0
        for bname, (h, t, parent) in BONES.items():
            if parent:
                eb[bname].parent = eb[parent]
                eb[bname].use_connect = (Vector(eb[parent].tail) - Vector(h)).length < 1e-4
        bpy.ops.object.mode_set(mode="OBJECT")
    for p in rig.pose.bones:
        p.rotation_mode = "XYZ"
    return rig


def build(sc, name="Jake", look=None, loc=(0, 0, 0), rot_z_deg=0.0, outline=0.0045, col=None):
    """Build the character in scene `sc`. Returns a Character handle."""
    look = look or C.JAKE
    ch = Character()
    ch.look = look
    M = ch.mats = _mats(look)

    root = empty(sc, name, loc, (0, 0, math.radians(rot_z_deg)), size=0.4, kind="CIRCLE", col=col)
    ch.root = root
    rig = ch.rig = _make_rig(sc, name, root)

    def part(pname, bm, mat, bone=None, parent=None, sub=1, line=True):
        ob = mesh_object(sc, f"{name}_{pname}", bm, mat, col=col)
        # origin at the part's own centre, so expressions scale it in place
        vs = ob.data.vertices
        c = sum((v.co for v in vs), Vector()) / max(1, len(vs))
        for v in vs:
            v.co -= c
        ob.location = c
        if sub:
            subsurf(ob, sub, sub)
        if line and outline:
            toon.outline(ob, outline)
        if bone:
            ob.parent = rig
            ob.parent_type = "BONE"
            ob.parent_bone = bone
            # rest pose: undo the bone-tail offset so world placement is kept
            pb = rig.data.bones[bone]
            m = pb.matrix_local.copy()
            m.translation = pb.tail_local
            ob.matrix_parent_inverse = m.inverted()
        elif parent:
            ob.parent = parent
        ch.parts[pname] = ob
        return ob

    # ---------------- head (anime proportions: ~6.8 heads tall)
    HC = Vector((0, 0.004, 1.672))   # head centre
    HS = 1.1                          # head scale vs. a realistic head

    def hp(x, y, z):
        return tuple(HC + Vector((x, y, z)) * HS)

    bm = bm_sphere(0.112 * HS, 32, 16, (0.93, 0.98, 1.06))
    for v in bm.verts:  # anime jaw: taper the lower half to a soft point
        if v.co.z < 0:
            t = min(1.0, -v.co.z / (0.118 * HS))
            v.co.x *= 1.0 - 0.42 * t * t
            v.co.y *= 1.0 - 0.18 * t
            v.co.y -= 0.018 * HS * t * t
    bm_transform(bm, HC)
    part("head", bm, M["skin"], "head")
    for s, sx in (("L", L), ("R", R)):
        part(f"ear.{s}", bm_transform(bm_sphere(0.024 * HS, 12, 8, (0.45, 0.8, 1.1)), hp(0.103 * sx, 0.01, -0.006)),
             M["skin"], "head")
        # eye = white sclera + big iris + highlight + thick upper lash
        part(f"sclera.{s}", bm_transform(bm_sphere(0.026 * HS, 16, 10, (0.95, 0.3, 1.0)),
                                         hp(0.043 * sx, -0.089, -0.006), (0, 0, -0.3 * sx)),
             M["eye_white"], "head", sub=0, line=False)
        eye = part(f"eye.{s}", bm_transform(bm_sphere(0.0205 * HS, 16, 10, (0.8, 0.32, 1.22)),
                                            hp(0.04 * sx, -0.094, -0.007), (0, 0, -0.3 * sx)),
                   M["eye"], "head", sub=0, line=False)
        eye["base_scale"] = tuple(eye.scale)
        hl = part(f"eye_hl.{s}", bm_transform(bm_sphere(0.0062 * HS, 10, 6, (1, 0.5, 1)),
                                              hp(0.033 * sx, -0.101, 0.004)), M["eye_white"], "head", sub=0, line=False)
        hl["base_scale"] = tuple(hl.scale)
        part(f"lash.{s}", bm_transform(bm_capsule(0.005 * HS, 0.042 * HS, 8, 4), hp(0.044 * sx, -0.094, 0.021),
                                       (0, math.radians(90 - 14 * sx), -0.3 * sx)), M["lash"], "head", sub=0, line=False)
        brow = part(f"brow.{s}", bm_transform(bm_capsule(0.0034 * HS, 0.032 * HS, 8, 4), hp(0.044 * sx, -0.097, 0.047),
                                              (0, math.radians(90 + 8 * sx), -0.3 * sx)), M["brow"], "head", sub=0, line=False)
        brow["base_loc"] = tuple(brow.location)
        bl = part(f"blush.{s}", bm_transform(bm_sphere(0.017 * HS, 12, 6, (1.3, 0.25, 0.7)),
                                             hp(0.058 * sx, -0.083, -0.034), (0, 0, -0.5 * sx)), M["blush"], "head", sub=0, line=False)
        bl.scale = (0, 0, 0)
    mouth = part("mouth", bm_transform(bm_capsule(0.0042 * HS, 0.016 * HS, 8, 4), hp(0, -0.098, -0.07),
                                       (0, math.radians(90), 0)), M["mouth"], "head", sub=0, line=False)
    mouth["base_scale"] = tuple(mouth.scale)
    part("nose", bm_transform(bm_sphere(0.007 * HS, 8, 6, (0.7, 1, 1.2)), hp(0, -0.106, -0.035)), M["skin"], "head",
         sub=0, line=False)

    # ---------------- hair: a scalp cap plus clumped, tapering locks that follow
    # the skull (fringe over the forehead, sides to the ears, short back).
    import bmesh
    cap = bm_sphere(0.119 * HS, 32, 16, (0.97, 1.0, 1.0))
    bmesh.ops.delete(cap, geom=[v for v in cap.verts
                                if (v.co.z < 0.03 * HS and v.co.y < -0.02) or v.co.z < -0.06 * HS], context="VERTS")
    bm_transform(cap, hp(0, 0.01, 0.012))
    part("hair_cap", cap, M["hair"], "head")

    locks = [
        # (azimuth deg [-90 = front], polar start deg from top, length, width, curl)
        (-90, 35, 0.105, 0.05, 0.25), (-70, 38, 0.1, 0.048, 0.25), (-110, 38, 0.1, 0.048, 0.25),
        (-50, 45, 0.095, 0.046, 0.3), (-130, 45, 0.095, 0.046, 0.3), (-80, 20, 0.11, 0.05, 0.3),
        (-100, 20, 0.11, 0.05, 0.3), (-25, 55, 0.085, 0.05, 0.25), (-155, 55, 0.085, 0.05, 0.25),
        (0, 55, 0.08, 0.055, 0.2), (180, 55, 0.08, 0.055, 0.2), (30, 60, 0.08, 0.055, 0.2),
        (150, 60, 0.08, 0.055, 0.2), (60, 62, 0.085, 0.06, 0.15), (120, 62, 0.085, 0.06, 0.15),
        (90, 60, 0.09, 0.06, 0.15), (90, 25, 0.1, 0.06, 0.2), (50, 30, 0.09, 0.055, 0.2),
        (130, 30, 0.09, 0.055, 0.2), (0, 25, 0.09, 0.05, 0.2), (180, 25, 0.09, 0.05, 0.2),
    ]
    hb = bmesh.new()
    centre = Vector(hp(0, 0.01, 0.012))
    rad = 0.121 * HS
    for az, pol, ln, wd, curl in locks:
        a, p = math.radians(az), math.radians(pol)
        n = Vector((math.cos(a) * math.sin(p), math.sin(a) * math.sin(p), math.cos(p)))  # outward normal
        down = (Vector((0, 0, -1)) - n * n.z).normalized()  # tangent, down the skull
        side = n.cross(down).normalized()
        segs = 6
        ring = []
        for i in range(segs + 1):
            t = i / segs
            ang = p + (ln / rad) * t  # walk down the sphere surface
            nn = Vector((math.cos(a) * math.sin(ang), math.sin(a) * math.sin(ang), math.cos(ang)))
            lift = 0.012 * HS * (1 - t) + curl * 0.02 * t * t   # flick out at the tips
            c = centre + nn * (rad + lift)
            w = wd * HS * (1 - t) ** 0.9 * 0.5 + 0.0015
            th = 0.012 * HS * (1 - t) + 0.002
            sd = nn.cross(Vector((math.cos(a) * math.cos(ang), math.sin(a) * math.cos(ang), -math.sin(ang)))).normalized()
            ring.append([hb.verts.new(c + sd * w), hb.verts.new(c + nn * th),
                         hb.verts.new(c - sd * w), hb.verts.new(c - nn * th * 0.3)])
        for i in range(segs):
            r0, r1 = ring[i], ring[i + 1]
            for j in range(4):
                hb.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
        hb.faces.new(list(reversed(ring[0])))
        hb.faces.new(ring[-1])
    hb.normal_update()
    bmesh.ops.recalc_face_normals(hb, faces=hb.faces)
    part("hair_locks", hb, M["hair"], "head", sub=1)

    # ---------------- neck, torso (mustard hoodie), hood, drawstrings
    part("neck", bm_limb((0, 0.008, 1.43), (0, 0.008, 1.57), 0.04, 0.037), M["skin"], "neck")
    chest = bm_capsule(0.15, 0.12, 24, 12)
    for v in chest.verts:
        v.co.y *= 0.62
        if v.co.z > 0.04:  # sloped shoulders
            v.co.z -= abs(v.co.x) * 0.25
    bm_transform(chest, (0, 0.01, 1.3))
    part("chest", chest, M["hoodie"], "chest")
    belly = bm_capsule(0.138, 0.14, 24, 12)
    for v in belly.verts:
        v.co.y *= 0.66
    bm_transform(belly, (0, 0.012, 1.07))
    part("belly", belly, M["hoodie"], "spine")
    part("hem", bm_transform(bm_torus(0.128, 0.022, 32, 8), (0, 0.012, 0.955), (0, 0, 0), (1.0, 0.68, 1.0)),
         M["hoodie"], "spine", sub=1)
    part("hood", bm_transform(bm_torus(0.085, 0.036, 32, 10), (0, 0.035, 1.45), (math.radians(-22), 0, 0),
                              (1.08, 0.95, 1.0)), M["hoodie"], "chest")
    part("collar_tee", bm_transform(bm_torus(0.048, 0.011, 24, 8), (0, -0.004, 1.448), (math.radians(-12), 0, 0)),
         M["tee"], "chest", line=False)
    for sx in (L, R):
        part(f"string.{'L' if sx > 0 else 'R'}",
             bm_limb((0.03 * sx, -0.088, 1.43), (0.034 * sx, -0.096, 1.3), 0.0055, 0.0065), M["tee"], "chest", sub=0)

    # ---------------- hips (jeans), legs
    hips = bm_capsule(0.128, 0.05, 24, 12)
    for v in hips.verts:
        v.co.y *= 0.72
    bm_transform(hips, (0, 0.01, 0.91))
    part("hips", hips, M["jeans"], "pelvis")
    for s, sx in (("L", L), ("R", R)):
        b = BONES
        part(f"thigh.{s}", bm_limb(b[f"thigh.{s}"][0], b[f"thigh.{s}"][1], 0.072, 0.056), M["jeans"], f"thigh.{s}")
        part(f"shin.{s}", bm_limb(b[f"shin.{s}"][0], (0.095 * sx, 0, 0.12), 0.055, 0.05), M["jeans"], f"shin.{s}")

    # ---------------- arms (hoodie sleeves), hands
    for s, sx in (("L", L), ("R", R)):
        b = BONES
        part(f"upper_arm.{s}", bm_limb(b[f"upper_arm.{s}"][0], b[f"upper_arm.{s}"][1], 0.055, 0.046),
             M["hoodie"], f"upper_arm.{s}")
        part(f"forearm.{s}", bm_limb(b[f"forearm.{s}"][0], b[f"forearm.{s}"][1], 0.045, 0.04),
             M["hoodie"], f"forearm.{s}")
        h0, h1 = Vector(b[f"hand.{s}"][0]), Vector(b[f"hand.{s}"][1])
        part(f"sleeve_cuff.{s}", bm_transform(bm_torus(0.036, 0.011, 16, 6), h0 + Vector((0, 0, 0.018))),
             M["hoodie"], f"forearm.{s}", sub=0)
        hand = bm_capsule(0.031, 0.012, 16, 8)
        for v in hand.verts:
            v.co.x *= 0.5
        bm_transform(hand, (h0.x, h0.y - 0.002, h0.z - 0.042))
        part(f"hand.{s}", hand, M["skin"], f"hand.{s}")
        # four slightly curled fingers + thumb (read well in the rail close-up)
        for i, fy in enumerate((-0.021, -0.007, 0.007, 0.02)):
            ln = (0.034, 0.038, 0.036, 0.03)[i]
            k = Vector((h0.x, h0.y + fy, h0.z - 0.07))
            m = k + Vector((-0.004 * sx, 0, -ln * 0.55))
            t = m + Vector((-0.011 * sx, 0, -ln * 0.45))
            part(f"finger{i}a.{s}", bm_limb(k, m, 0.0085, 0.0078, 8, 4), M["skin"], f"hand.{s}", sub=0)
            part(f"finger{i}b.{s}", bm_limb(m, t, 0.0078, 0.007, 8, 4), M["skin"], f"hand.{s}", sub=0)
        part(f"thumb.{s}", bm_limb(h0 + Vector((-0.006 * sx, -0.022, -0.03)), h0 + Vector((-0.012 * sx, -0.04, -0.065)),
                                   0.0105, 0.009), M["skin"], f"hand.{s}")

    # ---------------- detail pass: eyes, face, hoodie, jeans, watch
    for s, sx in (("L", L), ("R", R)):
        # iris ring + pupil + second highlight + lower lash, all scale with the eye
        part(f"pupil.{s}", bm_transform(bm_sphere(0.0105 * HS, 12, 8, (0.8, 0.3, 1.2)),
                                        hp(0.04 * sx, -0.0985, -0.009), (0, 0, -0.3 * sx)),
             M["lash"], "head", sub=0, line=False)
        part(f"eye_hl2.{s}", bm_transform(bm_sphere(0.0034 * HS, 8, 6, (1, 0.5, 1)),
                                          hp(0.046 * sx, -0.101, -0.018)), M["eye_white"], "head", sub=0, line=False)
        part(f"lowlash.{s}", bm_transform(bm_capsule(0.0022 * HS, 0.026 * HS, 6, 4), hp(0.043 * sx, -0.094, -0.033),
                                          (0, math.radians(90 + 6 * sx), -0.3 * sx)), M["lash"], "head", sub=0,
             line=False)
        part(f"ear_in.{s}", bm_transform(bm_sphere(0.012 * HS, 8, 6, (0.3, 0.6, 1.0)),
                                         hp(0.106 * sx, 0.006, -0.006)), M["mouth"], "head", sub=0, line=False)
    part("nose_line", bm_limb(hp(0.004, -0.108, -0.028), hp(-0.004, -0.11, -0.042), 0.0022, 0.002, 6, 4),
         M["brow"], "head", sub=0, line=False)
    # anime 'gloom lines' across the upper face (shown by the sick expression)
    m_gloom = toon.flat("JK_gloom", "#5B4B9A", 1.0, alpha=0.7)
    for i, gx in enumerate((-0.05, -0.028, -0.008, 0.012, 0.032, 0.052)):
        g = part(f"gloom{i}", bm_limb(hp(gx, -0.104 + abs(gx) * 0.25, 0.07), hp(gx, -0.108 + abs(gx) * 0.25, 0.012 + (i % 2) * 0.01),
                                       0.0026, 0.0018, 6, 4), m_gloom, "head", sub=0, line=False)
        g.scale = (0, 0, 0)
    # ahoge: the single rebellious curl on the crown
    ah = bmesh.new()
    pts = [Vector(hp(0, 0.02, 0.128)), Vector(hp(0.0, 0.0, 0.16)), Vector(hp(0.0, -0.03, 0.175)),
           Vector(hp(0.0, -0.05, 0.165))]
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        props_append(ah, bm_limb(a, b, 0.012 - i * 0.004, 0.009 - i * 0.003, 8, 4))
    part("ahoge", ah, M["hair"], "head", sub=1)
    # kangaroo pocket + aglets + ribbed cuffs + tee hem peeking out
    pocket = bm_box(0.2, 0.025, 0.1, 0.012, 2)
    for v in pocket.verts:
        v.co.x *= 1.0 - 0.25 * (v.co.z / 0.05 + 1) * 0.5   # trapezoid
    part("pocket", bm_transform(pocket, (0, -0.093, 1.04)), M["hoodie"], "spine", sub=0)
    for sx, sd in ((L, "L"), (R, "R")):
        part(f"aglet.{sd}", bm_limb((0.034 * sx, -0.096, 1.3), (0.035 * sx, -0.098, 1.275), 0.0075, 0.007, 8, 4),
             M["brow"], "chest", sub=0, line=False)
        h0 = Vector(BONES[f"hand.{sd}"][0])
        part(f"rib_cuff.{sd}", bm_transform(bm_torus(0.034, 0.009, 16, 6), h0 + Vector((0, 0, 0.032))),
             M["hoodie"], f"forearm.{sd}", sub=0)
        # jeans: outer side seam + rolled hem
        t0, t1 = Vector(BONES[f"thigh.{sd}"][0]), Vector(BONES[f"thigh.{sd}"][1])
        part(f"seam_thigh.{sd}", bm_limb(t0 + Vector((0.068 * sx, 0, -0.04)), t1 + Vector((0.054 * sx, 0, 0)),
                                         0.003, 0.003, 6, 4), M["brow"], f"thigh.{sd}", sub=0, line=False)
        part(f"hem_roll.{sd}", bm_transform(bm_torus(0.058, 0.016, 16, 6), (0.095 * sx, 0, 0.125)),
             M["jeans_light"], f"shin.{sd}", sub=0)
    part("tee_hem", bm_transform(bm_torus(0.125, 0.012, 32, 6), (0, 0.012, 0.93), (0, 0, 0), (1.0, 0.7, 1.0)),
         M["tee"], "pelvis", sub=0)
    # wristwatch on the left wrist (a small, recognisable 'Jake' detail)
    wl = Vector(BONES["hand.L"][0]) + Vector((0, 0, 0.012))
    part("watch_band", bm_transform(bm_torus(0.03, 0.007, 16, 6), wl), M["lash"], "forearm.L", sub=0)
    part("watch_face", bm_transform(bm_cylinder(0.013, 0.006, 16), wl + Vector((0.03, 0, 0)), (0, math.radians(90), 0)),
         M["watch"], "forearm.L", sub=0)

    # ---------------- IK controls (children of root, i.e. in character space)
    for s, sx in (("L", L), ("R", R)):
        ft = empty(sc, f"{name}_foot_IK.{s}", (0.095 * sx, 0, 0.085), parent=root, size=0.08, kind="CUBE", col=col)
        ch.ctrl[f"foot_IK.{s}"] = ft
        knee = empty(sc, f"{name}_knee_pole.{s}", (0.095 * sx, -0.6, 0.5), parent=rig, size=0.05, col=col)
        ch.ctrl[f"knee_pole.{s}"] = knee
        hd = empty(sc, f"{name}_hand_IK.{s}", (0.222 * sx, 0.0, 0.895), parent=root, size=0.06, kind="CUBE", col=col)
        ch.ctrl[f"hand_IK.{s}"] = hd
        elb = empty(sc, f"{name}_elbow_pole.{s}", (0.35 * sx, 0.5, 1.1), parent=rig, size=0.05, col=col)
        ch.ctrl[f"elbow_pole.{s}"] = elb

        ik = rig.pose.bones[f"shin.{s}"].constraints.new("IK")
        ik.name = "IK"
        ik.target, ik.pole_target = ft, knee
        ik.pole_angle = math.radians(-90)
        ik.chain_count = 2
        ik = rig.pose.bones[f"forearm.{s}"].constraints.new("IK")
        ik.name = "IK"
        ik.target, ik.pole_target = hd, elb
        ik.pole_angle = math.radians(-90)
        ik.chain_count = 2
        ik.influence = 0.0

        # shoes ride on the foot control so they stay flat and planted
        shoe = bm_capsule(0.05, 0.11, 16, 8)
        bm_transform(shoe, (0, 0, 0), (math.radians(90), 0, 0))
        for v in shoe.verts:
            v.co.x *= 0.85
            v.co.z *= 0.62
        bm_transform(shoe, (0, -0.06, -0.052))
        ob = part(f"shoe.{s}", shoe, M["shoes"], parent=ft)
        sole = bm_box(0.088, 0.24, 0.022, 0.008)
        bm_transform(sole, (0, -0.06, -0.075))
        part(f"sole.{s}", sole, M["sole"], parent=ft, sub=0)
        # sneaker details: toe cap, side stripe, laces, heel tab
        part(f"toecap.{s}", bm_transform(bm_sphere(0.045, 12, 8, (0.85, 0.9, 0.45)), (0, -0.16, -0.06)),
             M["sole"], parent=ft, sub=0, line=False)
        part(f"stripe.{s}", bm_limb((0.043 * sx, -0.02, -0.06), (0.04 * sx, -0.12, -0.045), 0.006, 0.006, 8, 4),
             M["stripe"], parent=ft, sub=0, line=False)
        for k in range(3):
            part(f"lace{k}.{s}", bm_transform(bm_box(0.04, 0.008, 0.006), (0, -0.1 + k * 0.025, -0.02 + k * 0.006)),
                 M["tee"], parent=ft, sub=0, line=False)
        part(f"heeltab.{s}", bm_transform(bm_box(0.02, 0.012, 0.04, 0.004), (0, 0.04, -0.03)), M["stripe"],
             parent=ft, sub=0, line=False)
    return ch


# ====================================================================== shared poses
def stand(ch, frame, interp="BEZIER"):
    """Neutral relaxed standing pose."""
    for s, sx in (("L", L), ("R", R)):
        ch.place(f"foot_IK.{s}", frame, (0.1 * sx, 0, 0.085), interp)
        key(ch.ctrl[f"foot_IK.{s}"], "rotation_euler", frame, (0, 0, 0), interp)
        ch.rot(f"upper_arm.{s}", frame, (0, 0, -5 * sx), interp)
        ch.rot(f"forearm.{s}", frame, (-10, 0, 0), interp)
        ch.rot(f"hand.{s}", frame, (0, 0, 0), interp)
    for b in ("spine", "chest", "neck", "head"):
        ch.rot(b, frame, (0, 0, 0), interp)
    ch.hips(frame, (0, 0, -0.01), (0, 0, 0), interp)
