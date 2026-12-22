"""The cast: fully modelled anime characters with a simple control rig.

build(sc, "jake" | "visitor" | "staff") appends the character made by
tools/make_characters.py and gives it this project's cel materials. The handle
has the animation API used by every shot (rot / ik / place / hips / walk, face shapes, eye direction, hands and hair follow-through).

Bone axes: spine/head  x = bend forward, y = turn, z = tilt.
           arms/legs   x = swing back,   y = twist, z = raise sideways.
           hands/feet  same axes as the character (x = left, -y = forward, z = up).
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

from . import config as C
from . import toon
from .util import empty, key, lin, link, load_image, smoothstep

DIR = os.path.join(C.ASSETS, "characters")
FINGERS = ("thumb", "index", "middle", "ring", "little")

# shadow tint (multiplied with the painted texture), cel threshold, ink colour
CLOTH_SHADE = "#8E8FBC"
SURF = {
    "face":     ("#F3B9AA", 0.10, "#6A2F27"),
    "body":     ("#F7CBBB", 0.20, "#6A2F27"),
    "hair":     ("#A07E8C", 0.20, "#26140E"),
    "hair2":    ("#A07E8C", 0.20, "#26140E"),
    "hairback": ("#A07E8C", 0.20, "#26140E"),
    "top":      ("#C98F78", 0.24, "#4A2712"),
    "string":   ("#C9BBC4", 0.24, "#4A2712"),
    "bottom":   (CLOTH_SHADE, 0.24, "#10162A"),
    "shoes":    (CLOTH_SHADE, 0.24, "#262B3D"),
    "tie":      (CLOTH_SHADE, 0.24, "#262B3D"),
    "glove":    ("#8FA6DC", 0.22, "#173A66"),
}
FACE_SETS = {
    # face shapes, blush, gloom
    "neutral":  ({}, 0.0, 0.0),
    "calm":     ({"BRW_Fun": 0.45, "MTH_Fun": 0.35, "EYE_Close": 0.04}, 0.0, 0.0),
    "happy":    ({"BRW_Fun": 0.6, "MTH_Fun": 0.8, "EYE_Joy": 0.12}, 0.0, 0.0),
    "sick":     ({"BRW_Sorrow": 1.0, "EYE_Close": 0.42, "EYE_Sorrow": 0.6, "MTH_Sorrow": 0.6, "MTH_A": 0.16}, 1.0, 1.0),
    "cough":    ({"BRW_Sorrow": 0.6, "BRW_Angry": 0.6, "EYE_Close": 1.0, "MTH_O": 0.75}, 1.0, 1.0),
    "inhale":   ({"BRW_Sorrow": 0.8, "BRW_Surprised": 0.4, "EYE_Close": 0.72, "MTH_A": 0.55}, 0.35, 0.0),
    "sneeze":   ({"BRW_Angry": 0.9, "EYE_Close": 1.0, "MTH_O": 1.0, "MTH_A": 0.35}, 0.6, 0.0),
    "surprise": ({"BRW_Surprised": 0.8, "EYE_Surprised": 0.5, "MTH_O": 0.35}, 0.4, 0.0),
}
FACE_KEYS = sorted({k for shapes, _b, _g in FACE_SETS.values() for k in shapes})


# ====================================================================== materials
def _tex(N, char, name):
    t = N.new("ShaderNodeTexImage")
    t.image = load_image(os.path.join(DIR, char, name + ".png"))
    t.interpolation = "Cubic"
    return t


def _output(N, L, col, alpha=None):
    em = N.new("ShaderNodeEmission")
    L.new(col, em.inputs["Color"])
    sh = em.outputs[0]
    if alpha is not None:
        tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        L.new(alpha, mx.inputs["Fac"])
        L.new(tr.outputs[0], mx.inputs[1])
        L.new(sh, mx.inputs[2])
        sh = mx.outputs[0]
    out = N.new("ShaderNodeOutputMaterial")
    L.new(sh, out.inputs["Surface"])


def _math(N, L, op, a, b=None):
    m = N.new("ShaderNodeMath")
    m.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            L.new(v, m.inputs[i])
    return m.outputs[0]


def _uv_blob(N, L, centre, size):
    """Soft 0..1 spot in UV space."""
    uv = N.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    mp = N.new("ShaderNodeMapping")
    mp.vector_type = "POINT"
    mp.inputs["Location"].default_value = (-centre[0] / size[0], -centre[1] / size[1], 0)
    mp.inputs["Scale"].default_value = (1 / size[0], 1 / size[1], 1)
    L.new(uv.outputs[0], mp.inputs["Vector"])
    ln = N.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L.new(mp.outputs[0], ln.inputs[0])
    m = N.new("ShaderNodeMapRange")
    m.interpolation_type = "SMOOTHSTEP"
    m.inputs["To Min"].default_value = 1.0
    m.inputs["To Max"].default_value = 0.0
    L.new(ln.outputs["Value"], m.inputs["Value"])
    return m.outputs["Result"]


def _surface(char, kind, uid):
    """Painted texture with a two-tone cel shadow and a thin back-light edge."""
    shade, threshold, _ink = SURF[kind]
    mat = bpy.data.materials.new(f"{uid}_{kind}")
    nt, N, L = toon._nodes(mat)
    alpha = None
    if kind == "string":
        base = N.new("ShaderNodeRGB")
        base.outputs[0].default_value = lin("#FFF3DC")
        col = base.outputs[0]
    elif kind == "glove":
        t = _tex(N, char, "body")
        bw = N.new("ShaderNodeRGBToBW")
        L.new(t.outputs["Color"], bw.inputs["Color"])
        col = toon._ramp(N, L, bw.outputs["Val"], [(0.25, lin("#2F6FB5")), (0.75, lin("#6DB9F0"))], "LINEAR")
    else:
        t = _tex(N, char, kind)
        col = t.outputs["Color"]
        if kind in ("body", "hair", "hair2", "hairback", "bottom"):
            alpha = t.outputs["Alpha"]
    values = {}
    if kind == "face":
        for nm, spots, tint, amt in (
                ("BLUSH", [((0.335, 0.395), (0.11, 0.075)), ((0.665, 0.395), (0.11, 0.075)), ((0.5, 0.43), (0.07, 0.04))],
                 "#F0524C", 0.8),
                ("GLOOM", [((0.5, 0.80), (0.75, 0.52))], "#7480C8", 0.7)):
            v = N.new("ShaderNodeValue")
            v.name = nm
            v.outputs[0].default_value = 0.0
            tot = None
            for c, sz in spots:
                b = _uv_blob(N, L, c, sz)
                tot = b if tot is None else _math(N, L, "MAXIMUM", tot, b)
            fac = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", tot, amt), v.outputs[0])
            col = toon._mix_rgb(N, L, fac, col, lin(tint), "MULTIPLY" if nm == "GLOOM" else "MIX")
            values[nm] = v.outputs[0]
    dark = toon._mix_rgb(N, L, 1.0, col, lin(shade), "MULTIPLY")
    out, fac = toon.cel(N, L, col, dark, threshold, soft=0.05 if kind == "face" else 0.03)
    # back-light edge, only on silhouettes that face up/away: reads as TV-anime rim light
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.22
    rim = toon._step(N, L, lw.outputs["Facing"], 0.80 if kind != "face" else 0.90, 0.02)
    out = toon._mix_rgb(N, L, _math(N, L, "MULTIPLY", rim, 0.30), out, toon.mood(N, L, "kk_lit"), "SCREEN")
    _output(N, L, out, alpha)
    return mat, values


def _feature(char, kind, uid):
    """Eyes, brows, lashes, mouth: painted, unlit (always crisp)."""
    mat = bpy.data.materials.new(f"{uid}_{kind}")
    nt, N, L = toon._nodes(mat)
    t = _tex(N, char, kind)
    col, alpha = t.outputs["Color"], t.outputs["Alpha"]
    ink = {"brow": "#4A2A18" if char != "visitor" else "#20232F", "lash": "#24130D", "eyeline": "#24130D"}
    if kind in ink:
        rgb = N.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = lin(ink[kind])
        col = rgb.outputs[0]
    elif kind == "highlight":
        rgb = N.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = lin("#FFFFFF")
        col = rgb.outputs[0]
        alpha = toon._step(N, L, alpha, 0.35, 0.15)
    elif kind == "eyewhite":
        col = toon._mix_rgb(N, L, 0.62, col, lin("#FFFFFF"))
        alpha = None
    elif kind == "mouth":
        alpha = None
    col = toon._mix_rgb(N, L, 1.0, col, toon.mood(N, L, "kk_lit"), "MULTIPLY")
    _output(N, L, col, alpha)
    return mat


# ====================================================================== handle
class Character:
    """Handle returned by build(): root empty, rig, IK controls and mesh parts."""
    foot_x = 0.09
    ankle = 0.121

    def __init__(self):
        self.root = self.rig = None
        self.ctrl, self.parts, self.mats, self.face_values, self._ink = {}, {}, {}, {}, {}

    def pb(self, bone):
        return self.rig.pose.bones[bone]

    def attach(self, ob, bone):
        """Parent an object placed in character space (relaxed rest pose) to a bone."""
        ob.parent, ob.parent_type, ob.parent_bone = self.rig, "BONE", bone
        b = self.rig.data.bones[bone]
        m = b.matrix_local.copy()
        m.translation = b.tail_local
        ob.matrix_parent_inverse = m.inverted()
        return ob

    def rot(self, bone, frame, deg, interp="BEZIER", easing="AUTO"):
        key(self.pb(bone), "rotation_euler", frame, tuple(math.radians(a) for a in deg), interp, easing)

    def place(self, ctrl, frame, loc, interp="BEZIER"):
        key(self.ctrl[ctrl], "location", frame, Vector(loc), interp)

    def hips(self, frame, loc=None, rot=None, interp="BEZIER", easing="AUTO"):
        """Whole-body offset from the rest pose (feet stay on their targets)."""
        if loc is not None:
            key(self.rig, "location", frame, Vector(loc), interp, easing)
        if rot is not None:
            key(self.rig, "rotation_euler", frame, tuple(math.radians(a) for a in rot), interp, easing)

    # ---------------------------------------------------- legs and arms
    def foot(self, side, frame, loc, pitch=0.0, interp="BEZIER"):
        """Foot target (sole contact point, root space) + heel-up pitch."""
        s = 1 if side == "L" else -1
        a = math.radians(pitch)
        # roll over the ball of the foot instead of the ankle
        ball = Vector((0, -0.10, 0))
        off = Matrix.Rotation(a, 3, "X") @ (Vector((0, 0, self.ankle)) - ball) + ball
        c = self.ctrl[f"foot_IK.{side}"]
        key(c, "location", frame, Vector(loc) + off, interp)
        key(c, "rotation_euler", frame, (a, 0, math.radians(6 * s)), interp)

    def ik(self, limb, frame, influence, interp="BEZIER"):
        side = limb.split(".")[1]
        key(self.pb(f"forearm.{side}").constraints["IK"], "influence", frame, influence, interp)
        key(self.pb(f"hand.{side}").constraints["Orient"], "influence", frame, influence, interp)

    def hand_to(self, side, frame, loc, rot=None, interp="BEZIER", easing="AUTO"):
        """Wrist position (and hand rotation in degrees) in root space."""
        c = self.ctrl[f"hand_IK.{side}"]
        key(c, "location", frame, Vector(loc), interp, easing)
        if rot is not None:
            key(c, "rotation_euler", frame, tuple(math.radians(a) for a in rot), interp, easing)

    def hand_aim(self, side, frame, loc, fingers, palm, interp="BEZIER", easing="AUTO"):
        """Wrist position plus where the fingers point and the palm faces (root space)."""
        B = self.rig.data.bones
        s = 1 if side == "L" else -1

        def frame3(f, p):
            f = Vector(f).normalized()
            p = Vector(p)
            p = (p - f * p.dot(f)).normalized()
            return Matrix((f, p, f.cross(p))).transposed()

        rest = frame3(B[f"middle1.{side}"].head_local - B[f"hand.{side}"].head_local, (-s, 0, 0))
        c = self.ctrl[f"hand_IK.{side}"]
        e = (frame3(fingers, palm) @ rest.transposed()).to_euler("XYZ", c.rotation_euler)
        self.hand_to(side, frame, loc, tuple(math.degrees(a) for a in e), interp, easing)

    def ink(self, frame, scale, interp="BEZIER"):
        """Key the outline weight (thinner in close-ups, bolder in wide shots)."""
        for ob in self.parts.values():
            m = ob.modifiers.get("Outline")
            if m:
                base = self._ink.setdefault(ob.name, m.thickness)
                key(m, "thickness", frame, base * scale, interp)

    def fingers(self, side, frame, curl=0.0, thumb=None, spread=0.0, interp="BEZIER"):
        """curl 0 = relaxed, 1 = fist, negative = stretched flat (degrees scale built in).
        Give four values for index..little, each a number or one number per joint."""
        thumb = curl if thumb is None else thumb
        for i, f in enumerate(FINGERS):
            for k, amt in ((1, 62), (2, 78), (3, 50)):
                c = curl
                if isinstance(curl, (tuple, list)):
                    c = curl[i - 1] if f != "thumb" else thumb
                    if isinstance(c, (tuple, list)):        # one value per joint
                        c = c[k - 1]
                if f == "thumb":
                    c, amt = thumb, (22, 34, 46)[k - 1]
                z = spread * (i - 2.5) if k == 1 and f != "thumb" else 0.0
                key(self.pb(f"{f}{k}.{side}"), "rotation_euler", frame, (math.radians(amt * c), 0, math.radians(z)),
                    interp)

    # ---------------------------------------------------- face
    def expression(self, frame, name, interp="BEZIER", easing="AUTO"):
        shapes, blush, gloom = FACE_SETS[name]
        for k in FACE_KEYS:
            self.shape(k, frame, shapes.get(k, 0.0), interp, easing)
        for nm, v in (("BLUSH", blush), ("GLOOM", gloom)):
            key(self.face_values[nm], "default_value", frame, v, interp, easing)

    def shape(self, name, frame, value, interp="BEZIER", easing="AUTO"):
        for ob in (self.parts["FaceSkin"], self.parts["FaceFeatures"]):
            key(ob.data.shape_keys.key_blocks[name], "value", frame, value, interp, easing)

    def blink(self, frame, base=0.0):
        """Quick 7-frame blink on top of the current look."""
        for f, v in ((frame, base), (frame + 2, 1.0), (frame + 3, 1.0), (frame + 7, base)):
            self.shape("EYE_Close", f, v)

    def look(self, frame, yaw=0.0, pitch=0.0, interp="BEZIER"):
        """Eye direction in degrees (yaw + = to the character's left)."""
        for s in ("L", "R"):
            p = self.pb(f"J_Adj_{s}_FaceEye")
            p.rotation_mode = "XYZ"
            key(p, "rotation_euler", frame, (math.radians(pitch), math.radians(yaw), 0), interp)

    def bone_world(self, sc, bone, frame=None):
        """Evaluated world matrix of a bone (works in background mode)."""
        if frame is not None:
            sc.frame_set(frame)
        dg = sc.view_layers[0].depsgraph
        dg.update()
        r = self.rig.evaluated_get(dg)
        return r.matrix_world @ r.pose.bones[bone].matrix

    def mouth_point(self, sc, frame):
        """World position of the lips."""
        return self.bone_world(sc, "head", frame) @ self.rig.data.bones["head"].matrix_local.inverted() @ self.mouth_rest

    # ---------------------------------------------------- hair and cords
    def follow_through(self, f0, f1, drive, amount=1.0, lag=3, sway=1.2, seed=0.0):
        """Hair and hood cords trail the head: `drive(frame)` returns the
        head's forward pitch in degrees; the tips lag and overshoot it."""
        sec = [p for p in self.rig.pose.bones if p.name.startswith("J_Sec") and "Hood" != p.name[-4:]]
        for i, p in enumerate(sec):
            p.rotation_mode = "XYZ"
        vals, x, v = {}, 0.0, 0.0
        for f in range(f0, f1 + 1):
            target = drive(f) - drive(max(f0, f - lag))
            v = v * 0.72 + (target - x) * 0.22
            x += v
            vals[f] = x
        for i, p in enumerate(sec):
            for f in range(f0, f1 + 1, 2):
                a = -vals[f] * amount * 1.4 + sway * math.sin(f * 0.13 + i * 0.9 + seed)
                key(p, "rotation_euler", f, (math.radians(a), 0, math.radians(0.5 * sway * math.sin(f * 0.1 + i))),
                    "LINEAR")

    # ---------------------------------------------------- walk cycle
    def walk(self, f0, f1, dist, start_speed_ramp=6, stop_ramp=10, step=0.62, lift=0.075,
             arm_swing=20.0, bob=0.028, arms=("L", "R"), arms_until=None):
        """Walk `dist` metres forward with planted feet, heel strike and toe-off."""
        n = f1 - f0
        stride = 2 * step

        def travelled(f):
            t = (f - f0) / n
            a, b = start_speed_ramp / n, stop_ramp / n
            v = 1.0 / (1 - a / 2 - b / 2)
            if t < a:
                return dist * v * t * t / (2 * a)
            if t > 1 - b:
                return dist * (1 - v * (1 - t) ** 2 / (2 * b))
            return dist * v * (t - a / 2)

        offs = {"L": 0.0, "R": 0.5}
        for f in range(f0, f1 + 1):
            s = travelled(f)
            slow = min(1.0, max(0.0, (f1 - f) / max(stop_ramp, 1)))
            for side, sx in (("L", 1), ("R", -1)):
                u = s / stride + offs[side]
                k = math.floor(u)
                p = u - k
                plant = lambda kk: (kk + 0.3 - offs[side]) * stride
                if p < 0.6:
                    y, z = plant(k), 0.0
                    pitch = 14 * smoothstep(1 - p / 0.10) * -1 if p < 0.10 else 26 * smoothstep((p - 0.42) / 0.18)
                else:
                    w = smoothstep((p - 0.6) / 0.4)
                    y = plant(k) + (plant(k + 1) - plant(k)) * w
                    z = lift * math.sin(math.pi * w)
                    pitch = 26 - 40 * w
                self.foot(side, f, (self.foot_x * sx, -y, z), pitch * (0.25 + 0.75 * slow), "LINEAR")
            ph = 2 * math.pi * s / stride
            self.hips(f, loc=(0.018 * math.sin(ph), -s, -0.035 + bob * math.cos(2 * ph) * 0.5),
                      rot=(2, 2.5 * math.sin(ph), -6 * math.sin(ph)), interp="LINEAR")
            sw = arm_swing * math.sin(ph) * (0.2 + 0.8 * slow)
            if arms_until is None or f <= arms_until:
                for side, k in (("L", -1), ("R", 1)):
                    if side in arms:
                        self.rot(f"upper_arm.{side}", f, (k * sw + 3, 0, 0), "LINEAR")
                        self.rot(f"forearm.{side}", f, (-14 - max(0, -k * sw) * 0.9, 0, 0), "LINEAR")
            self.rot("chest", f, (2, 7 * math.sin(ph), 0), "LINEAR")
        return travelled


# ====================================================================== builder
def build(sc, char="jake", name=None, loc=(0, 0, 0), rot_z_deg=0.0, outline=0.0022, drop=()):
    """Append a cast member to scene `sc`. `drop` lists material parts to hide
    (for example ("tie",))."""
    name = name or char.capitalize()
    with bpy.data.libraries.load(os.path.join(DIR, char + ".blend")) as (src, dst):
        dst.objects = list(src.objects)
    ch = Character()
    ch.root = empty(sc, name, loc, (0, 0, math.radians(rot_z_deg)), size=0.4, kind="CIRCLE")
    obs = {o.name.split(".")[0]: o for o in dst.objects}
    ch.rig = obs.pop("Rig")
    ch.rig.name = name + "_rig"
    ch.rig.parent = ch.root
    link(sc, ch.rig)
    ch.rig.hide_render = True
    uid = f"{sc.name}_{name}"
    for part, ob in obs.items():
        ob.name = f"{name}_{part}"
        ob.parent = ch.rig
        link(sc, ob)
        ch.parts[part] = ob
        me = ob.data
        kinds = [m.name.split(".")[0] for m in me.materials]
        slots = [p.material_index for p in me.polygons]    # clear() resets these
        me.materials.clear()
        for i, k in enumerate(kinds):
            if i not in slots:            # empty slot left over from the split face
                m = toon.outline_mat(None)
            elif k in SURF:
                m, vals = _surface(char, k, uid)
                ch.face_values.update(vals)
            else:
                m = _feature(char, k, uid)
            me.materials.append(m)
            if i in slots:
                ch.mats[k] = m
        me.polygons.foreach_set("material_index", slots)
        if part == "Body":
            import bmesh
            bm = bmesh.new()
            bm.from_mesh(me)
            top = kinds.index("top")
            cuff = max(abs(v.co.x) for f in bm.faces if f.material_index == top for v in f.verts) - 0.05
            # skin that is always inside the sleeve would poke through on big arm moves
            gone = [f for f in bm.faces if kinds[f.material_index] in drop or (
                kinds[f.material_index] == "body" and all(0.13 < abs(v.co.x) < cuff for v in f.verts))]
            bmesh.ops.delete(bm, geom=gone, context="FACES")
            bm.to_mesh(me)
            bm.free()
        for p in me.polygons:
            p.use_smooth = True
        if part != "FaceFeatures" and outline:
            for k in kinds:       # one ink colour per material: warm lines on skin, dark on cloth
                me.materials.append(toon.outline_mat(SURF[k][2] if k in SURF else None))
            m = ob.modifiers.new("Outline", "SOLIDIFY")
            m.thickness = outline * (0.8 if part in ("FaceSkin", "Hair") else 1.0)
            m.offset = 1.0
            m.use_flip_normals = True
            m.use_rim = False
            m.material_offset = len(kinds)
    B = ch.rig.data.bones
    # the lips: skin that moves most when the mouth opens
    kb = ch.parts["FaceSkin"].data.shape_keys.key_blocks
    moved = sorted(((kb["MTH_A"].data[i].co - kb["Basis"].data[i].co).length, i) for i in range(len(kb["Basis"].data)))[-12:]
    ch.mouth_rest = sum((kb["Basis"].data[i].co for _d, i in moved), Vector()) / len(moved)
    ch.mouth_rest.x = 0.0
    ch.head_rest = B["head"].head_local.copy()

    for s, sx in (("L", 1), ("R", -1)):
        ank, wrist = B[f"foot.{s}"].head_local, B[f"hand.{s}"].head_local
        ch.ankle, ch.foot_x = ank.z, abs(ank.x) + 0.03
        for c, p, par in ((f"foot_IK.{s}", ank, ch.root), (f"hand_IK.{s}", wrist, ch.root),
                          (f"knee_pole.{s}", Vector((0.12 * sx, -0.9, 0.55)), ch.rig),
                          (f"elbow_pole.{s}", Vector((0.45 * sx, 0.7, 1.1)), ch.rig)):
            ch.ctrl[c] = empty(sc, f"{name}_{c}", p, parent=par, size=0.06)
        for bone, tgt, pole in ((f"shin.{s}", f"foot_IK.{s}", f"knee_pole.{s}"),
                                (f"forearm.{s}", f"hand_IK.{s}", f"elbow_pole.{s}")):
            ik = ch.pb(bone).constraints.new("IK")
            ik.name = "IK"
            ik.target, ik.pole_target = ch.ctrl[tgt], ch.ctrl[pole]
            ik.pole_angle = math.radians(-90 if bone.startswith("shin") else 90)   # knees and elbows roll oppositely
            ik.chain_count = 2
        for bone, tgt in ((f"foot.{s}", f"foot_IK.{s}"), (f"hand.{s}", f"hand_IK.{s}")):
            cr = ch.pb(bone).constraints.new("COPY_ROTATION")
            cr.name = "Orient"
            cr.target = ch.ctrl[tgt]
        ch.pb(f"forearm.{s}").constraints["IK"].influence = 0.0
        ch.pb(f"hand.{s}").constraints["Orient"].influence = 0.0
    return ch


def stand(ch, frame, interp="BEZIER"):
    """Relaxed standing pose with a slight, natural asymmetry."""
    for s, sx in (("L", 1), ("R", -1)):
        ch.foot(s, frame, (ch.foot_x * sx, 0.0 if s == "L" else 0.03, 0), 0, interp)
        ch.rot(f"upper_arm.{s}", frame, (2, 0, 0), interp)
        ch.rot(f"forearm.{s}", frame, (-12, 0, 0), interp)
        ch.rot(f"hand.{s}", frame, (0, 0, 0), interp)
        ch.fingers(s, frame, 0.12, interp=interp)
    for b in ("spine", "chest", "neck", "head"):
        ch.rot(b, frame, (0, 0, 0), interp)
    ch.hips(frame, (0, 0, -0.012), (0, 0, 0), interp)
