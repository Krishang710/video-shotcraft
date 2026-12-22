"""Props and effects: product bottle, bacteria, droplets, cloth + gloved hand,
countdown HUD and the Keep Klear logo lock-up.
"""
import math
import os
import random

import bpy
import bmesh
from mathutils import Vector, Matrix

from . import config as C
from . import toon
from .util import (lin, bm_box, bm_plane, bm_cylinder, bm_sphere, bm_capsule, bm_limb, bm_lathe, bm_torus,
                   bm_transform, mesh_object, empty, text, image_plane, key, keys, show, subsurf, link, load_image)


def _append(dst, src, mat_index):
    """Merge bmesh `src` into `dst`, tagging the new faces with a material slot."""
    me = bpy.data.meshes.new("_tmp")
    src.to_mesh(me)
    src.free()
    n0 = len(dst.faces)
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)
    dst.faces.ensure_lookup_table()
    for f in dst.faces[n0:]:
        f.material_index = mat_index


# ====================================================================== product
def _bottle_metal(name):
    """Polished aluminium drawn the way the poster shows it: hard vertical
    light/dark streaks that converge on the shoulder. The streaks are tied to
    the view (like real reflections), so they slide as the bottle turns.
    Node 'SWEEP' is a keyable glint position (-1.6 .. 1.6, off = 9).
    """
    if name in toon._cache:
        return toon._cache[name]
    mat = bpy.data.materials.new(name)
    nt, N, L = toon._nodes(mat)
    az, up = _view_azimuth(N, L)
    m = N.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = -1.0, 1.0
    L.new(az, m.inputs["Value"])
    g = lambda h: lin(h)
    streaks = toon._ramp(N, L, m.outputs["Result"], [
        (0.00, g("#8794A3")), (0.11, g("#8E9AA8")), (0.17, g("#A9AFB6")), (0.215, g("#FFFFFF")), (0.29, g("#FFFFFF")),
        (0.335, g("#54585E")), (0.385, g("#5C6066")), (0.43, g("#9A9EA3")), (0.57, g("#9A9EA3")), (0.615, g("#5A5E64")),
        (0.66, g("#52565C")), (0.70, g("#C9CED6")), (0.735, g("#FFFFFF")), (0.78, g("#EEF3FA")), (0.83, g("#A3A8AF")),
        (0.90, g("#8E9AA8")), (1.0, g("#8794A3"))], "LINEAR")
    dome = toon._ramp(N, L, up, [(0.0, (0, 0, 0, 1)), (0.56, (0, 0, 0, 1)), (0.64, (1, 1, 1, 1))], "LINEAR")
    dcol = toon._ramp(N, L, up, [(0.0, g("#E4EAF1")), (0.70, g("#DCE3EC")), (0.80, g("#93A1B0")), (1.0, g("#8C9BAB"))],
                      "LINEAR")
    bw = N.new("ShaderNodeRGBToBW")
    L.new(dome, bw.inputs["Color"])
    col = toon._mix_rgb(N, L, bw.outputs["Val"], streaks, dcol)
    col = _sweep(N, L, az, col, 0.9)
    col = toon._mix_rgb(N, L, 1.0, col, toon.mood(N, L, "kk_lit"), "MULTIPLY")
    _emit(N, L, col)
    toon._cache[name] = mat
    return mat


def _view_azimuth(N, L):
    """Sideways facing (-1 left .. 1 right) and upward facing (0..1), seen from camera."""
    geo = N.new("ShaderNodeNewGeometry")
    vt = N.new("ShaderNodeVectorTransform")
    vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
    L.new(geo.outputs["Normal"], vt.inputs[0])
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(vt.outputs[0], sep.inputs[0])

    def m(op, a, b=0.0):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    ang = m("ARCTAN2", sep.outputs["X"], m("ABSOLUTE", sep.outputs["Z"]))
    return m("DIVIDE", ang, math.pi / 2), m("ABSOLUTE", sep.outputs["Y"])


def _sweep(N, L, az, col, strength):
    v = N.new("ShaderNodeValue")
    v.name = "SWEEP"
    v.outputs[0].default_value = 9.0
    d = N.new("ShaderNodeMath")
    d.operation = "SUBTRACT"
    L.new(az, d.inputs[0])
    L.new(v.outputs[0], d.inputs[1])
    a = N.new("ShaderNodeMath")
    a.operation = "ABSOLUTE"
    L.new(d.outputs[0], a.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.05, 0.16
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = strength, 0.0
    L.new(a.outputs[0], mr.inputs["Value"])
    return toon._mix_rgb(N, L, mr.outputs["Result"], col, (1.25, 1.35, 1.45, 1))


def _emit(N, L, col):
    em = N.new("ShaderNodeEmission")
    L.new(col, em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(em.outputs[0], out.inputs["Surface"])


def _bottle_label(name):
    if name in toon._cache:
        return toon._cache[name]
    mat = bpy.data.materials.new(name)
    nt, N, L = toon._nodes(mat)
    tex = N.new("ShaderNodeTexImage")
    tex.image = load_image(os.path.join(C.ASSETS, "brand", "label.png"))
    tex.interpolation = "Cubic"
    az, _up = _view_azimuth(N, L)
    m = N.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = -1.0, 1.0
    L.new(az, m.inputs["Value"])
    sh = toon._ramp(N, L, m.outputs["Result"], [
        (0.0, lin("#D9DEE8")), (0.14, lin("#F4F6FA")), (0.24, lin("#FFFFFF")), (0.60, lin("#FFFFFF")),
        (0.76, lin("#D3D7DF")), (0.86, lin("#AEB4C0")), (1.0, lin("#A3ABB9"))], "LINEAR")
    col = toon._mix_rgb(N, L, 1.0, tex.outputs["Color"], sh, "MULTIPLY")
    col = _sweep(N, L, az, col, 0.45)
    col = toon._mix_rgb(N, L, 1.0, col, toon.mood(N, L, "kk_lit"), "MULTIPLY")
    _emit(N, L, col)
    toon._cache[name] = mat
    return mat


def key_sweep(sc, f0, f1):
    """Slide one bright glint across the bottle between two frames."""
    for m in ("P_metal_", "P_label_"):
        s = toon._cache[m + sc.name].node_tree.nodes["SWEEP"].outputs[0]
        key(s, "default_value", f0 - 1, 9.0, "CONSTANT")
        key(s, "default_value", f0, -1.3, "SINE", "EASE_IN_OUT")
        key(s, "default_value", f1, 1.3, "CONSTANT")
        key(s, "default_value", f1 + 1, 9.0, "CONSTANT")


BOTTLE_H = 0.240        # native size in metres, cap included
BOTTLE_LABEL_Z = 0.078  # middle of the label


def bottle(sc, name="KK_Bottle", loc=(0, 0, 0), scale=1.0, col=None, outline=0.0009):
    """The Keep Klear bottle from the client's poster: silver body, rounded
    shoulder, white ribbed screw cap with a notched ring. Returns the root;
    the cap is its own object (<name>_cap) so it can be unscrewed.
    """
    root = empty(sc, name, loc, size=0.1, kind="CUBE", col=col)
    root.scale = (scale, scale, scale)
    m_metal = _bottle_metal("P_metal_" + sc.name)      # per scene: each shot keys its own glint
    m_cap = toon.toon("P_cap", "#FFFFFF", "#C3CBDA", rim=0.0, threshold=0.34)
    ink = "#3A4664"
    R = 0.0510
    prof = [(0.0, 0.0), (R - 0.006, 0.0), (R - 0.0025, 0.0009), (R - 0.0007, 0.0032), (R, 0.0062)]
    prof += [(R, z) for z in (0.04, 0.08, 0.12, 0.162)]
    for i in range(1, 15):          # shoulder: a rounded, slightly flattened dome
        a = math.radians(90 * i / 15)
        prof.append((0.0185 + (R - 0.0185) * math.cos(a) ** 0.92, 0.162 + 0.037 * math.sin(a)))
    prof += [(0.0183, 0.1992), (0.0181, 0.2005), (0.0181, 0.2065)]
    ob = mesh_object(sc, name + "_body", bm_lathe(prof, 128), m_metal, parent=root, col=col)
    toon.outline(ob, outline, ink)

    lb = bmesh.new()
    seg, z0, z1, r = 160, 0.0206, 0.1357, R + 0.0004
    uv = lb.loops.layers.uv.new("UVMap")
    rings = [[lb.verts.new((r * math.cos(a), r * math.sin(a), z))
              for a in (-math.pi / 2 - math.pi + 2 * math.pi * i / seg for i in range(seg + 1))] for z in (z0, z1)]
    for i in range(seg):
        f = lb.faces.new((rings[0][i], rings[0][i + 1], rings[1][i + 1], rings[1][i]))
        for lp, (u, v) in zip(f.loops, ((i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, 1), (i / seg, 1))):
            lp[uv].uv = (u, v)
    mesh_object(sc, name + "_label", lb, _bottle_label("P_label_" + sc.name), parent=root, col=col)

    def ribbed(profile, ribs, depth, duty, per=6):
        bm, n = bmesh.new(), ribs * per
        rows = []
        for rr, z, cut in profile:
            rows.append([bm.verts.new(((rr - (depth * cut if (i % per) < duty else 0)) * math.cos(2 * math.pi * i / n),
                                       (rr - (depth * cut if (i % per) < duty else 0)) * math.sin(2 * math.pi * i / n), z))
                         for i in range(n)])
        for a, b in zip(rows[:-1], rows[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(list(reversed(rows[0])))
        bm.faces.new(rows[-1])
        bm.normal_update()
        return bm

    cb = bmesh.new()
    _append(cb, ribbed([(0.0212, 0.2125, 0), (0.0214, 0.2145, 0), (0.0214, 0.2150, 1), (0.0214, 0.2352, 1),
                        (0.0213, 0.2362, 0), (0.0207, 0.2384, 0), (0.0192, 0.2396, 0), (0.0, 0.2400, 0)][:-1], 56, 0.0009, 3),
            0)
    cap = mesh_object(sc, name + "_cap", cb, m_cap, parent=root, col=col)
    rg = mesh_object(sc, name + "_ring", ribbed([(0.0224, 0.2058, 0), (0.0227, 0.2062, 1), (0.0227, 0.2118, 1),
                                                 (0.0224, 0.2122, 0)], 24, 0.0011, 1, 8), m_cap, parent=root, col=col)
    # ink hulls around plain cylinders, so the ribs do not turn into spikes
    for part, hull in ((cap, [(0.0, 0.2120), (0.0212, 0.2120), (0.0214, 0.2150), (0.0214, 0.2352), (0.0207, 0.2384),
                              (0.0192, 0.2396), (0.0, 0.2400)]),
                       (rg, [(0.0, 0.2058), (0.0224, 0.2058), (0.0227, 0.2064), (0.0227, 0.2116), (0.0224, 0.2122),
                             (0.0, 0.2122)])):
        big = [(r + outline * (1 if r else 0), z + outline * (0.8 if z > 0.21 else -0.8)) for r, z in hull]
        bm = bm_lathe(big, 64)
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        mesh_object(sc, part.name + "_ink", bm, toon.outline_mat(ink), parent=part, col=col)
    return root


# ====================================================================== germs
_germ_mesh = {}


def _germ_materials():
    P = C.PALETTE
    return [
        toon.toon("G_body_green", P["germ_green"], "#4E9A2C", rim=0.4, rim_color="#E8FFB0", spec=0.4, spec_size=0.6),
        toon.toon("G_spot", "#5FA834", "#3C7A1E", rim=0.0),
        toon.flat("G_eye_white", "#FFFFFF"),
        toon.flat("G_pupil", P["germ_dark"]),
        toon.toon("G_body_purple", P["germ_purple"], "#5B2C9E", rim=0.4, rim_color="#F0D9FF", spec=0.4,
                  spec_size=0.6),
        toon.toon("G_body_pink", P["germ_pink"], "#A83074", rim=0.4, rim_color="#FFE0F0", spec=0.4, spec_size=0.6),
    ]


def _germ_bm(kind):
    """Unit-size germ (about 1 unit long) built in one mesh with material slots."""
    rnd = random.Random(kind)
    bm = bmesh.new()
    body_slot = {"rod": 0, "coccus": 4, "pink": 5}[kind]
    if kind == "rod":
        _append(bm, bm_transform(bm_capsule(0.28, 0.5, 24, 12), (0, 0, 0), (0, math.radians(90), 0)), body_slot)
        for i in range(6):
            a = rnd.uniform(0, 2 * math.pi)
            x = rnd.uniform(-0.35, 0.35)
            p = Vector((x, 0.27 * math.cos(a), 0.27 * math.sin(a)))
            _append(bm, bm_transform(bm_sphere(0.05, 10, 6, (1, 1, 0.35)), p,
                                     Vector((0, 0, 1)).rotation_difference(p - Vector((x, 0, 0))).to_euler()), 1)
        # flagella: wavy tails from the back end
        for j in range(3):
            pts = []
            ang = (j - 1) * 0.5
            for t in range(9):
                s = t / 8
                pts.append(Vector((0.5 + s * 0.6, math.sin(ang) * s * 0.4 + 0.05 * math.sin(s * 9 + j),
                                   math.cos(ang) * 0.0 + 0.07 * math.sin(s * 11 + j * 2))))
            for a0, a1 in zip(pts[:-1], pts[1:]):
                _append(bm, bm_limb(a0, a1, 0.022, 0.018, 6, 4), 1)
        eye_front = 0.0
        eye_z, eye_y = 0.2, -0.17
    else:
        r = 0.3
        _append(bm, bm_sphere(r, 24, 12), body_slot)
        for i in range(3):
            a = 2 * math.pi * i / 3 + 0.4
            _append(bm, bm_transform(bm_sphere(r * 0.7, 16, 8), (0.42 * math.cos(a), 0.3 + 0.1 * math.sin(a),
                                                                  0.42 * math.sin(a))), body_slot)
        for i in range(10):
            d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
            _append(bm, bm_transform(bm_cone(0.05, 0.0, 0.12), d * (r + 0.04),
                                     Vector((0, 0, 1)).rotation_difference(d).to_euler()), body_slot)
        eye_front, eye_z, eye_y = 0.0, 0.1, -0.24
    # angry cartoon eyes on the front (-Y)
    for sx in (-1, 1):
        c = Vector((eye_front + 0.09 * sx, eye_y, eye_z))
        _append(bm, bm_transform(bm_sphere(0.075, 14, 8, (1, 0.6, 1.1)), c), 2)
        _append(bm, bm_transform(bm_sphere(0.036, 10, 6, (1, 0.6, 1)), c + Vector((-0.012 * sx, -0.04, -0.01))), 3)
        _append(bm, bm_transform(bm_box(0.11, 0.03, 0.025), c + Vector((0.0, -0.03, 0.08)),
                                 (0, math.radians(-25 * sx), 0)), 3)
    return bm


def bm_cone(r1, r2, depth, segments=12):
    from .util import bm_cone as _c
    b = _c(r1, r2, depth, segments)
    bm_transform(b, (0, 0, depth / 2))
    return b


def germ(sc, kind="rod", name="germ", loc=(0, 0, 0), size=1.0, rot=(0, 0, 0), col=None, outline=0.02,
         seed=0, wiggle=True):
    """One bacterium object (shares mesh data with others of its kind)."""
    if kind not in _germ_mesh:
        bm = _germ_bm(kind)
        me = bpy.data.meshes.new("GERM_" + kind)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        for m in _germ_materials():
            me.materials.append(m)
        _germ_mesh[kind] = me
    ob = bpy.data.objects.new(name, _germ_mesh[kind])
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = (size, size, size)
    link(sc, ob, col)
    if outline:
        toon.outline(ob, outline)
    if wiggle:
        jiggle(ob, seed)
    return ob


def jiggle(ob, seed=0, rot_amp=0.12, scale_amp=0.05, speed=6.0):
    """Looping organic wobble with F-curve noise (no keyframes needed)."""
    key(ob, "rotation_euler", 1)
    key(ob, "scale", 1)
    from .util import _fcurves
    for fc in _fcurves(ob):
        if fc.data_path in ("rotation_euler", "scale"):
            m = fc.modifiers.new("NOISE")
            m.scale = speed
            m.strength = rot_amp if fc.data_path == "rotation_euler" else scale_amp * ob.scale[fc.array_index] * 2
            m.phase = seed * 7.3 + fc.array_index * 3.1 + (0 if fc.data_path == "scale" else 50)


# ====================================================================== droplets
def droplet_material():
    return toon.toon("DROPLET", "#CFF5D9", "#86C99A", rim=0.6, rim_color="#FFFFFF", spec=0.8, spec_size=0.65,
                     alpha=0.85, threshold=0.3)


def droplet(sc, name, radius, col=None):
    ob = mesh_object(sc, name, bm_sphere(radius, 12, 8), droplet_material(), col=col)
    toon.outline(ob, radius * 0.12)
    return ob


# ====================================================================== cloth
def cloth(sc, name="CLOTH", col=None, rail_r=0.024):
    """Folded microfibre cloth draped over a rail that runs along X.
    Origin = top of the rail."""
    m = toon.toon("CL_cloth", C.CLOTH, "#E39A2E", rim=0.0, threshold=0.25, pattern="dots", pattern_scale=170.0,
                  pattern_strength=0.22)
    m_hem = toon.toon("CL_hem", "#FFF1B0", "#E8B45C", rim=0.0, threshold=0.25)
    bm = bmesh.new()
    nx, ns, half, length = 28, 36, 0.115, 0.19
    r = rail_r + 0.004
    rows = []
    for i in range(nx + 1):
        x = (i / nx - 0.5) * length
        row = []
        for j in range(ns + 1):
            s = (j / ns * 2 - 1) * half
            wave = 0.005 * math.sin(x * 62 + 1.3) + 0.003 * math.sin(x * 121)
            arc = r * math.pi / 2
            if abs(s) < arc:
                a = s / r
                y, z = r * math.sin(a), r * math.cos(a) - rail_r
            else:
                d = abs(s) - arc
                sg = 1 if s > 0 else -1
                y, z = sg * (r + (d * 0.10 + wave * d / 0.05) * (1 if sg < 0 else 0.3)), -rail_r - d
            row.append(bm.verts.new((x + 0.004 * math.sin(s * 70), y, z)))
        rows.append(row)
    for i in range(nx):
        for j in range(ns):
            f = bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
            f.material_index = 1 if j in (0, ns - 1) or i in (0, nx - 1) else 0
    bm.normal_update()
    ob = mesh_object(sc, name, bm, [m, m_hem], col=col)
    t = ob.modifiers.new("thick", "SOLIDIFY")
    t.thickness, t.offset = 0.006, 1.0
    subsurf(ob, 1, 1)
    toon.outline(ob, 0.0016, "#6B3E12")
    return ob


# ====================================================================== poster ribbon
RIBBON = ("#1767CE", "#4797F6", "#8CC1FB", "#D3E7FC", "#4797F6", "#1767CE")


def ribbon(sc, name, path, width, f_in, f_out, col=None, colors=RIBBON, taper=0.25):
    """Layered blue ribbon from the client's poster. `path(u)` gives the centre
    line for u in 0..1; the ribbon draws itself on between f_in and f_out."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    n = 140
    pts = [Vector(path(i / n)) for i in range(n + 1)]
    rows = []
    for i, p in enumerate(pts):
        t = (pts[min(n, i + 1)] - pts[max(0, i - 1)]).normalized()
        side = Vector((-t.z, 0, t.x)).normalized()
        w = width * (1 - taper * abs(2 * i / n - 1)) / 2
        rows.append((bm.verts.new(p - side * w), bm.verts.new(p + side * w)))
    for i in range(n):
        f = bm.faces.new((rows[i][0], rows[i + 1][0], rows[i + 1][1], rows[i][1]))
        for lp, c in zip(f.loops, ((i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1))):
            lp[uv].uv = c
    mat = bpy.data.materials.new(f"RIBBON_{sc.name}_{name}")
    nt, N, L = toon._nodes(mat)
    un = N.new("ShaderNodeUVMap")
    un.uv_map = "UVMap"
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(un.outputs[0], sep.inputs[0])
    col_ = toon._ramp(N, L, sep.outputs["Y"], [(i / len(colors), lin(c)) for i, c in enumerate(colors)])
    v = N.new("ShaderNodeValue")
    gt = N.new("ShaderNodeMath")
    gt.operation = "LESS_THAN"
    L.new(sep.outputs["X"], gt.inputs[0])
    L.new(v.outputs[0], gt.inputs[1])
    em = N.new("ShaderNodeEmission")
    L.new(col_, em.inputs["Color"])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L.new(gt.outputs[0], mx.inputs["Fac"])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(em.outputs[0], mx.inputs[2])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(mx.outputs[0], out.inputs["Surface"])
    ob = mesh_object(sc, name, bm, mat, smooth=False, col=col)
    ob.visible_shadow = False
    key(v.outputs[0], "default_value", f_in, 0.0, "QUART", "EASE_IN_OUT")
    key(v.outputs[0], "default_value", f_out, 1.01)
    return ob


# ====================================================================== HUD countdown
def countdown_hud(sc, cam, f_in, f_start, f_end, f_out, dist=1.0, pos=(0.22, 0.09), col=None):
    """Camera-locked drying timer with a draining ring (length: C.DRY_MINUTES).

    Time is compressed: the whole dry runs from f_start to f_end, then a
    check mark and 'READY' pop on. Everything stays a real 3D object, so it
    picks up motion blur and depth with the shot.
    """
    P = C.PALETTE
    hud = empty(sc, "HUD", (pos[0] * dist, pos[1] * dist, -dist), size=0.02, col=col)
    hud.scale = (dist,) * 3          # same size on screen at any distance
    hud.parent = cam
    m_disc = toon.flat("HUD_disc", "#FFFFFF", 1.0, alpha=0.92)
    m_track = toon.flat("HUD_track", "#D7EEF8")
    m_ring = toon.flat("HUD_ring", P["kk_sky"], 1.2)
    m_txt = toon.flat("HUD_text", P["kk_navy"])
    m_ok = toon.flat("HUD_ok", "#2BB673", 1.1)
    R = 0.075
    disc = mesh_object(sc, "HUD_disc", bm_transform(bm_cylinder(R * 1.25, 0.001, 64), (0, 0, -0.002),
                                                    (math.radians(90), 0, 0)), m_disc, parent=hud, col=col)
    disc.rotation_euler = (math.radians(-90), 0, 0)
    track = mesh_object(sc, "HUD_track", bm_torus(R, R * 0.07, 96, 8), m_track, parent=hud, col=col)

    # draining ring: a curve whose bevel end is keyed
    cu = bpy.data.curves.new("HUD_ring", "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    n = 96
    sp.points.add(n)
    for i in range(n + 1):
        a = math.pi / 2 - 2 * math.pi * i / n
        sp.points[i].co = (R * math.cos(a), R * math.sin(a), 0.001, 1)
    cu.bevel_depth = R * 0.085
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    cu.materials.append(m_ring)
    ring = bpy.data.objects.new("HUD_ring", cu)
    ring.parent = hud
    link(sc, ring, col)
    key(cu, "bevel_factor_end", f_start, 1.0, "LINEAR")
    key(cu, "bevel_factor_end", f_end, 0.0, "LINEAR")

    # digits: one text object per displayed value (crisp, no per-frame scripting)
    total = C.DRY_MINUTES * 60
    vals = list(range(total, -1, -total // 20))
    span = f_end - f_start
    for i, v in enumerate(vals):
        t = text(sc, f"HUD_t{v:03d}", f"{v // 60}:{v % 60:02d}", R * 0.55, (0, 0.004, 0.002), (0, 0, 0), m_txt,
                 parent=hud, col=col)
        a = f_start + round(span * i / (len(vals) - 1))
        b = f_start + round(span * (i + 1) / (len(vals) - 1)) if i < len(vals) - 1 else f_end + 4
        if i == 0:
            a = f_in
        show(t, a, b)
    lab = text(sc, "HUD_label", "DRYING", R * 0.2, (0, -R * 0.42, 0.002), (0, 0, 0), m_txt, bold=False,
               parent=hud, col=col, spacing=1.3)
    show(lab, f_in, f_end + 4)
    # check + READY
    chk = empty(sc, "HUD_check", (0, 0.01, 0.003), size=0.01, parent=hud, col=col)
    mesh_object(sc, "HUD_check_a", bm_limb((-0.03, 0.0, 0), (-0.008, -0.022, 0), 0.008, 0.008), m_ok, parent=chk,
                col=col)
    mesh_object(sc, "HUD_check_b", bm_limb((-0.008, -0.022, 0), (0.035, 0.028, 0), 0.008, 0.008), m_ok, parent=chk,
                col=col)
    rd = text(sc, "HUD_ready", "READY", R * 0.24, (0, -R * 0.45, 0.002), (0, 0, 0), m_ok, parent=hud, col=col,
              spacing=1.2)
    for ob in (chk, rd):
        key(ob, "scale", f_end + 3, (0, 0, 0), "CONSTANT")
        key(ob, "scale", f_end + 4, (0.01, 0.01, 0.01), "BACK", "EASE_OUT")
        key(ob, "scale", f_end + 12, (1, 1, 1))
    # whole HUD pops in and out
    key(hud, "scale", f_in, (0, 0, 0), "BACK", "EASE_OUT")
    key(hud, "scale", f_in + 9, (dist * 1.15,) * 3)
    key(hud, "scale", f_out - 7, (dist * 1.15,) * 3, "BACK", "EASE_IN")
    key(hud, "scale", f_out, (0, 0, 0))
    return hud


# ====================================================================== logo lock-up
def logo_lockup(sc, name="LOGO", loc=(0, 0, 0), rot=(math.radians(90), 0, 0), height=0.12, col=None,
                with_poly=True):
    """Keep Klear mark + 'Keep' (bold navy) 'Klear' (light sky) + 'by Polyamyna'.

    Wordmark is live 3D text in Raleway (matches the supplied logo and is
    razor sharp at any size); mark and Polyamyna logo are the supplied PNGs.
    Returns dict of parts so shots can animate each piece.
    """
    P = C.PALETTE
    root = empty(sc, name, loc, rot, size=0.05, col=col)
    m_keep = toon.flat("LOGO_keep", P["kk_blue"])
    m_klear = toon.flat("LOGO_klear", P["kk_sky"])
    m_by = toon.flat("LOGO_by", P["poly_grey"])
    parts = {"root": root}
    h = height
    parts["mark"] = image_plane(sc, name + "_mark", os.path.join(C.ASSETS, "brand", "keepklear-mark.png"), h * 1.25,
                                (0, h * 0.05, 0), (0, 0, 0), parent=root, col=col)
    parts["keep"] = text(sc, name + "_keep", "Keep", h, (0, 0, 0), (0, 0, 0), m_keep, align="LEFT",
                         parent=root, col=col)
    parts["klear"] = text(sc, name + "_klear", "Klear", h, (0, 0, 0), (0, 0, 0), m_klear, bold=False,
                          align="LEFT", parent=root, col=col)
    # measure the live text and centre the lock-up on the root
    sc.view_layers[0].update()
    wm = parts["mark"].dimensions.x
    wk = parts["keep"].dimensions.x
    wl = parts["klear"].dimensions.x
    gap = h * 0.35
    x = -(wm + gap + wk + h * 0.22 + wl) / 2
    parts["mark"].location.x = x + wm / 2
    parts["keep"].location.x = x + wm + gap
    parts["klear"].location.x = x + wm + gap + wk + h * 0.22   # word space: "Keep Klear"
    if with_poly:
        parts["by"] = text(sc, name + "_by", "by", h * 0.36, (0, -h * 0.98, 0), (0, 0, 0), m_by, bold=False,
                           align="LEFT", parent=root, col=col)
        parts["poly"] = image_plane(sc, name + "_poly", os.path.join(C.ASSETS, "brand", "polyamyna-logo.png"),
                                    h * 0.62, (0, -h * 0.98, 0), (0, 0, 0), parent=root, col=col)
        sc.view_layers[0].update()
        wb, wp = parts["by"].dimensions.x, parts["poly"].dimensions.x
        x2 = -(wb + h * 0.15 + wp) / 2 + (wm + gap) / 2
        parts["by"].location.x = x2
        parts["poly"].location.x = x2 + wb + h * 0.15 + wp / 2
    return parts


# ====================================================================== little FX
def halo(sc, name, loc, radius, color="#FFFFFF", strength=0.5, col=None, parent=None, face=None):
    """Soft round glow (additive). `face`: camera object it always turns to."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    c = bm.verts.new((0, 0, 0))
    ring = [bm.verts.new((radius * math.cos(2 * math.pi * i / 48), radius * math.sin(2 * math.pi * i / 48), 0))
            for i in range(48)]
    for i in range(48):
        f = bm.faces.new((c, ring[i], ring[(i + 1) % 48]))
        for lp in f.loops:
            lp[uv].uv = (0, 0 if lp.vert is c else 1)
    ob = mesh_object(sc, name, bm, toon.light_shape(name + "_MAT", color, strength), parent=parent, smooth=False, col=col)
    ob.location = loc
    ob.visible_shadow = False
    if face is not None:
        t = ob.constraints.new("COPY_ROTATION")
        t.target = face
    return ob


def sparkle(sc, name, loc, f0, size=0.05, color="#FFFFFF", life=10, rot=(math.radians(90), 0, 0), col=None,
            parent=None):
    """Four-point star that twinkles once (scale 0 -> size -> 0, with a spin)."""
    m = toon.flat("FX_sparkle_" + color.lstrip("#"), color, 2.0)
    bm = bmesh.new()
    for ang in (0, math.pi / 2):
        d = bm_box(1.0, 0.18, 0.001)
        for v in d.verts:
            v.co.y *= (1 - abs(v.co.x) * 2) if abs(v.co.x) > 0 else 1
        bm_transform(d, (0, 0, 0), (0, 0, ang))
        _append(bm, d, 0)
    ob = mesh_object(sc, name, bm, m, parent=parent, smooth=False, col=col)
    ob.location = loc
    ob.rotation_euler = rot
    key(ob, "scale", f0, (0, 0, 0), "BACK", "EASE_OUT")
    key(ob, "scale", f0 + life // 2, (size, size, size), "SINE", "EASE_IN")
    key(ob, "scale", f0 + life, (0, 0, 0))
    key(ob, "rotation_euler", f0, rot, "LINEAR")
    key(ob, "rotation_euler", f0 + life, (rot[0], rot[1] + math.radians(90), rot[2]), "LINEAR")
    return ob


def ring_pulse(sc, name, loc, f0, radius=0.1, color=None, life=12, rot=(0, 0, 0), thickness=0.08, col=None,
               parent=None):
    """Expanding, thinning ring (impact / activation shockwave)."""
    color = color or C.PALETTE["kk_sky"]
    m = toon.flat("FX_ring_" + color.lstrip("#"), color, 1.8)
    ob = mesh_object(sc, name, bm_torus(1.0, thickness, 64, 8), m, parent=parent, smooth=True, col=col)
    ob.location = loc
    ob.rotation_euler = rot
    key(ob, "scale", f0 - 1, (0, 0, 0), "CONSTANT")
    key(ob, "scale", f0, (radius * 0.2, radius * 0.2, radius * 0.2), "EXPO", "EASE_OUT")
    key(ob, "scale", f0 + life - 2, (radius, radius, radius * 0.2), "LINEAR")
    key(ob, "scale", f0 + life, (0, 0, 0))
    return ob


def keyable_emission(name, color, strength=1.0):
    """Flat emissive material; returns (mat, strength_socket) for keyframing."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat, em.inputs["Strength"]
