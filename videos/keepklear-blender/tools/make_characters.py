"""Turn the CC0 VRoid sample models into this project's cast.

    python tools/make_characters.py <folder with HairSample_Male.vrm, Sakurada_Fumiriya.vrm>

Both source models are released by pixiv under CC0 (the licence is also in
each file's own metadata). For every character this:
  * turns the model to face -Y and drops helper objects
  * adds a simple control rig (arms-down rest pose, IK-ready legs and arms,
    curlable fingers) that drives the original skinning bones
  * names the face shapes (EYE_Close, MTH_A, BRW_Angry ...)
  * recolours the painted textures into our wardrobe
and writes assets/characters/<name>.blend + <name>/*.png. Materials are made
at build time by kk/anime.py, so the look can be tuned without re-running this.
"""
import json
import math
import os
import shutil
import struct
import sys
import tempfile

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "characters")

DENIM = ("#141D2E", "#30486E", "#6C8AB8")
CAST = {
    "jake": dict(src="HairSample_Male.vrm", hair=("#24130B", "#6A4023", "#BE8650"),
                 top=("#8F5414", "#EBAE38", "#FBD06A"), bottom=DENIM, shoes=("#7F8A9C", "#E9EDF2", "#FFFFFF"),
                 iris=("#1E0E07", "#7B4A22", "#E2A75C")),
    "visitor": dict(src="Sakurada_Fumiriya.vrm", hair=("#0E1018", "#2C3244", "#8290B4"),
                    top=("#123B36", "#2E7F70", "#63B8A4"), shirt=True, bottom=("#241C2B", "#54465F", "#8F7F9C"),
                    shoes=("#2A1A12", "#6B432A", "#B07E55"), iris=("#0C1A22", "#2E6E86", "#8FD3E2")),
    "staff": dict(src="Sakurada_Fumiriya.vrm", hair=("#1F120C", "#4A2E1E", "#94694A"),
                  top=("#1C5C6B", "#46A9B8", "#8FDCE2"), bottom=("#1C5C6B", "#46A9B8", "#8FDCE2"),
                  shoes=("#7F8A9C", "#E9EDF2", "#FFFFFF"), iris=("#1E0E07", "#7B4A22", "#E2A75C")),
}


# ---------------------------------------------------------------- textures
def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def grade(px, ramp, lo, hi, mask=None):
    """Map the painted light/dark detail of a texture onto a 3-colour ramp."""
    lum = px[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    t = np.clip((lum - lo) / max(hi - lo, 1e-4), 0, 1)[..., None]
    a, b, c = map(rgb, ramp)
    new = np.where(t < 0.5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1))
    m = 1.0 if mask is None else mask[..., None]
    px[..., :3] = px[..., :3] * (1 - m) + new * m


def load(img):
    a = np.empty(img.size[0] * img.size[1] * 4, np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)      # row 0 = bottom


def recolour(kind, px, look):
    lum = px[..., :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    vis = lum[px[..., 3] > 0.5]
    lo, hi = np.percentile(vis, (2, 98)) if vis.size else (0, 1)
    if kind == "hair":
        grade(px, look["hair"], lo, hi)
    elif kind == "iris":
        grade(px, look["iris"], 0.05, 0.6)
    elif kind == "bottom":
        grade(px, look["bottom"], 0.0, 0.24)
    elif kind == "shoes":
        grade(px, look["shoes"], 0.04, 0.2)
    elif kind == "top":
        if look["src"].startswith("Hair"):
            grade(px, look["top"], 0.45, 0.95)
        else:
            knit = np.clip((0.36 - lum) / 0.06, 0, 1)                    # dark knit vs white shirt
            sat = px[..., :3].max(-1) - px[..., :3].min(-1)
            knit *= np.clip((0.35 - sat) / 0.06, 0, 1)
            knit[: int(px.shape[0] * 0.0)] = 0
            shirt = 1 - knit
            if look.get("shirt"):
                grade(px, ("#8FA3C8", "#E6ECF7", "#FFFFFF"), 0.2, 0.9, shirt)
            else:
                grade(px, look["top"], 0.1, 0.95, shirt)
            grade(px, look["top"], 0.08, 0.3, knit)


# ---------------------------------------------------------------- rig
def rot_y(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Y")


def rot_x(deg):
    return Matrix.Rotation(math.radians(deg), 3, "X")


def bone_matrix(head, x, y):
    y = y.normalized()
    z = x.cross(y).normalized()
    x = y.cross(z).normalized()
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = head
    return m


def build_rig(arm):
    bones = arm.data.bones
    J = {b.name: b.head_local.copy() for b in bones}
    REST = {b.name: b.matrix_local.copy() for b in bones}
    ctrl = {}      # name -> (matrix, length, parent)
    drive = {}     # deform bone -> (control, 3x3 pose rotation, posed head)
    I = Matrix.Identity(3)

    def straight(name, a, b, parent):
        d = Vector(b) - Vector(a)
        ctrl[name] = ("ends", Vector(a), Vector(b), parent)
        return d

    c = lambda n: J[f"J_Bip_C_{n}"]
    straight("pelvis", c("Hips"), c("Spine"), None)
    straight("spine", c("Spine"), c("Chest"), "pelvis")
    straight("chest", c("Chest"), c("Neck"), "spine")
    straight("neck", c("Neck"), c("Head"), "chest")
    straight("head", c("Head"), c("Head") + Vector((0, 0, 0.2)), "neck")
    for d, cc in (("Hips", "pelvis"), ("Spine", "spine"), ("Chest", "chest"), ("UpperChest", "chest"),
                  ("Neck", "neck"), ("Head", "head")):
        drive[f"J_Bip_C_{d}"] = (cc, I, c(d))

    for S, s in (("L", 1), ("R", -1)):
        j = lambda n: J[f"J_Bip_{S}_{n}"]
        # legs keep their pose; the control knee sits a touch forward so IK bends the right way
        knee = j("LowerLeg") + Vector((0, -0.015, 0))
        straight(f"thigh.{S}", j("UpperLeg"), knee, "pelvis")
        straight(f"shin.{S}", knee, j("Foot"), f"thigh.{S}")
        ctrl[f"foot.{S}"] = ("mat", Matrix.Translation(j("Foot")), 0.12, f"shin.{S}")
        drive[f"J_Bip_{S}_UpperLeg"] = (f"thigh.{S}", I, j("UpperLeg"))
        drive[f"J_Bip_{S}_LowerLeg"] = (f"shin.{S}", I, j("LowerLeg"))
        drive[f"J_Bip_{S}_Foot"] = (f"foot.{S}", I, j("Foot"))
        # arms: from the T-pose down to a relaxed hang
        r_sh = rot_y(5 * s)
        r_ua = rot_y(77 * s)
        r_fa = rot_x(-9) @ rot_y(82 * s)
        p_sh = j("Shoulder")
        p_ua = p_sh + r_sh @ (j("UpperArm") - p_sh)
        p_fa = p_ua + r_ua @ (j("LowerArm") - j("UpperArm"))
        p_ha = p_fa + r_fa @ (j("Hand") - j("LowerArm"))
        straight(f"shoulder.{S}", p_sh, p_ua, "chest")
        elbow = p_fa + Vector((0, 0.012, 0))
        straight(f"upper_arm.{S}", p_ua, elbow, f"shoulder.{S}")
        straight(f"forearm.{S}", elbow, p_ha, f"upper_arm.{S}")
        ctrl[f"hand.{S}"] = ("mat", Matrix.Translation(p_ha), 0.08, f"forearm.{S}")
        drive[f"J_Bip_{S}_Shoulder"] = (f"shoulder.{S}", r_sh, p_sh)
        drive[f"J_Bip_{S}_UpperArm"] = (f"upper_arm.{S}", r_ua, p_ua)
        drive[f"J_Bip_{S}_LowerArm"] = (f"forearm.{S}", r_fa, p_fa)
        drive[f"J_Bip_{S}_Hand"] = (f"hand.{S}", r_fa, p_ha)
        for fi, fname in enumerate(("Thumb", "Index", "Middle", "Ring", "Little")):
            parent, base_r, pos, prev = f"hand.{S}", r_fa, p_ha, j("Hand")
            for k in (1, 2, 3):
                jn = f"{fname}{k}"
                pos = pos + base_r @ (j(jn) - prev)
                prev = j(jn)
                d = (J.get(f"J_Bip_{S}_{fname}{k + 1}") or J[f"J_Bip_{S}_{fname}3_end"]) - j(jn)
                if fname == "Thumb":
                    axis = d.cross(Vector((s, 0, -0.9))).normalized()
                    relax = 6
                else:
                    axis = Vector((0, s, 0))
                    relax = 9 + 2 * fi
                base_r = base_r @ Matrix.Rotation(math.radians(relax), 3, axis)   # relaxed curl
                cn = f"{fname.lower()}{k}.{S}"
                ctrl[cn] = ("mat", bone_matrix(pos, base_r @ axis, base_r @ d), max(d.length, 0.01), parent)
                drive[f"J_Bip_{S}_{jn}"] = (cn, base_r, pos)
                parent = cn

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for n in [b.name for b in eb if b.name.endswith("_end") or b.name == "Root"]:
        eb.remove(eb[n])
    for n, spec in ctrl.items():
        b = eb.new(n)
        if spec[0] == "ends":
            b.head, b.tail, b.roll = spec[1], spec[2], 0.0
        else:
            b.head, b.tail = (0, 0, 0), (0, spec[2], 0)
            b.matrix = spec[1]
        b.use_deform = False
    for n, spec in ctrl.items():
        if spec[3]:
            eb[n].parent = eb[spec[3]]
    for dn, (cn, _r, _p) in drive.items():
        eb[dn].use_connect = False
        eb[dn].parent = eb[cn]
    bpy.ops.object.mode_set(mode="OBJECT")
    # constant offset T-pose rest -> relaxed pose, stored on the skinning bones
    for dn, (_cn, r, p) in drive.items():
        m = REST[dn]
        posed = Matrix.Translation(p) @ r.to_4x4() @ Matrix.Translation(-J[dn]) @ m
        arm.pose.bones[dn].matrix_basis = m.inverted() @ posed
    for b in arm.pose.bones:
        if b.name in ctrl:
            b.rotation_mode = "XYZ"
    cc = arm.data.collections.new("Controls")
    dd = arm.data.collections.new("Skinning")
    for b in arm.data.bones:
        (cc if b.name in ctrl else dd).assign(b)
    dd.is_visible = False


# ---------------------------------------------------------------- one character
def convert(name, src_dir):
    look = CAST[name]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tmp = tempfile.mkdtemp()
    glb = os.path.join(tmp, "m.glb")
    shutil.copy(os.path.join(src_dir, look["src"]), glb)
    with open(glb, "rb") as fh:
        fh.read(12)
        n, _ = struct.unpack("<II", fh.read(8))
        gltf = json.loads(fh.read(n))
    meta = gltf["extensions"]["VRM"]["meta"]
    assert meta["licenseName"] == "CC0" and meta["commercialUssageName"] == "Allow", meta
    shapes = gltf["meshes"][0]["primitives"][0]["extras"]["targetNames"]
    bpy.ops.import_scene.gltf(filepath=glb)

    arm = bpy.data.objects["Armature"]
    meshes = {k: bpy.data.objects[k] for k in ("Face", "Body", "Hair001")}
    for ob in list(bpy.data.objects):
        if ob is not arm and ob not in meshes.values():
            bpy.data.objects.remove(ob, do_unlink=True)
    turn = Matrix.Rotation(math.pi, 4, "Z")
    for ob in meshes.values():
        ob.data.transform(turn, shape_keys=True)
        ob.data.update()
    arm.data.transform(turn)
    for i, kb in enumerate(meshes["Face"].data.shape_keys.key_blocks[1:]):
        kb.name = shapes[i].split("Fcl_")[-1]

    build_rig(arm)

    # textures
    tdir = os.path.join(OUT, name)
    shutil.rmtree(tdir, ignore_errors=True)
    os.makedirs(tdir)
    for mat in {m for ob in meshes.values() for m in ob.data.materials}:
        print("  material", mat.name)
        img = next((nd.image for nd in (mat.node_tree.nodes if mat.node_tree else ()) if nd.type == "TEX_IMAGE"
                    and nd.image), None)
        if img is None:
            continue
        key = next(k for t, k in (("FaceBrow", "brow"), ("FaceMouth", "mouth"), ("EyeIris", "iris"),
                                  ("EyeHighlight", "highlight"), ("EyeWhite", "eyewhite"), ("EyeExtra", "extra"),
                                  ("Eyelash", "lash"), ("Eyeline", "eyeline"), ("_Face_", "face"), ("_Body_", "body"),
                                  ("Tops", "top"), ("Bottoms", "bottom"), ("Shoes", "shoes"), ("AccessoryNeck", "tie"),
                                  ("HairBack", "hairback"), ("_HAIR_02", "hair2"), ("HAIR", "hair")) if t in mat.name)
        mat.name = key
        px = load(img)
        recolour(key.rstrip("2").replace("hairback", "hair"), px, look)
        out = bpy.data.images.new(key, img.size[0], img.size[1], alpha=True)
        out.pixels.foreach_set(np.clip(px, 0, 1).ravel())
        out.filepath_raw, out.file_format = os.path.join(tdir, key + ".png"), "PNG"
        out.save()
        bpy.data.images.remove(out)

    body = meshes["Body"].data
    gi = {g.index: g.name for g in meshes["Body"].vertex_groups}

    def vweight(v, part):
        return sum(g.weight for g in v.groups if part in gi.get(g.group, ""))

    if name == "jake":      # cream drawstrings
        body.materials.append(bpy.data.materials.new("string"))
        k = len(body.materials) - 1
        for p in body.polygons:
            if all(vweight(body.vertices[i], "HoodString") > 0.5 for i in p.vertices):
                p.material_index = k
    if name == "staff":     # nitrile gloves
        body.materials.append(bpy.data.materials.new("glove"))
        k = len(body.materials) - 1
        fingers = ("Hand", "Thumb", "Index", "Middle", "Ring", "Little")
        skin = [i for i, m in enumerate(body.materials) if m.name == "body"][0]
        for p in body.polygons:
            if p.material_index == skin and all(sum(vweight(body.vertices[i], f) for f in fingers) > 0.35
                                                for i in p.vertices):
                p.material_index = k

    # face skin separate from eyes/brows/mouth: only the skin gets an ink outline
    face = meshes["Face"]
    skin = [i for i, m in enumerate(face.data.materials) if m.name == "face"][0]
    fskin = face.copy()
    fskin.data = face.data.copy()
    bpy.context.scene.collection.objects.link(fskin)
    for ob, keep_skin in ((fskin, True), (face, False)):
        bm = bmesh.new()
        bm.from_mesh(ob.data)       # shape keys travel with the vertices
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index == skin) != keep_skin], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
    fskin.name, face.name, meshes["Hair001"].name, arm.name = "FaceSkin", "FaceFeatures", "Hair", "Rig"

    for m in bpy.data.materials:        # plain placeholders, real ones come from kk/anime.py
        m.use_nodes = False
        if m.node_tree:
            m.node_tree.nodes.clear()
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)
    objs = {arm, fskin, face, meshes["Hair001"], meshes["Body"]}
    bpy.data.libraries.write(os.path.join(OUT, name + ".blend"), objs, compress=True)
    shutil.rmtree(tmp)
    print("wrote", name, [(o.name, len(o.data.polygons), sorted({o.data.materials[p.material_index].name for p in o.data.polygons})) for o in objs if o.type == "MESH"])


if __name__ == "__main__":
    for nm in (sys.argv[2:] or CAST):
        convert(nm, sys.argv[1])
