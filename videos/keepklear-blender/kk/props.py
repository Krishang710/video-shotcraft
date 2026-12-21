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
def bottle(sc, name="KK_Bottle", loc=(0, 0, 0), scale=1.0, col=None, outline=0.0025):
    """Keep Klear trigger-spray bottle (~27 cm). Returns its root empty.

    Body is lathed; the label is a UV-wrapped band using assets/brand/label.png.
    Replace label.png with the real artwork and everything updates.
    """
    root = empty(sc, name, loc, size=0.1, kind="CUBE", col=col)
    root.scale = (scale, scale, scale)
    m_body = toon.toon("P_body", C.PALETTE["bottle_white"], "#C9D6E2", rim=0.35, rim_color=C.PALETTE["kk_sky"],
                       spec=0.8, spec_size=0.6, threshold=0.3)
    m_head = toon.toon("P_head", C.PALETTE["kk_blue"], C.PALETTE["kk_navy"], rim=0.35, rim_color=C.PALETTE["kk_sky"],
                       spec=0.6, spec_size=0.55, threshold=0.3)
    m_trigger = toon.toon("P_trigger", C.PALETTE["kk_sky"], "#3F93BC", rim=0.3, spec=0.5)
    m_label = toon.toon_image("P_label", load_image(os.path.join(C.ASSETS, "brand", "label.png")), spec=0.35,
                              rim=0.25)

    prof = [(0.0, 0.0), (0.062, 0.0), (0.07, 0.008), (0.072, 0.03), (0.072, 0.17), (0.068, 0.2), (0.052, 0.225),
            (0.03, 0.24), (0.022, 0.25), (0.022, 0.262)]
    body = bm_lathe(prof, 64)
    ob = mesh_object(sc, name + "_body", body, m_body, parent=root, col=col)
    subsurf(ob, 1, 2)
    if outline:
        toon.outline(ob, outline)

    # label band, UV wrapped (u = angle, front of label faces -Y)
    lb = bmesh.new()
    seg, z0, z1, r = 96, 0.035, 0.165, 0.0735
    uv = lb.loops.layers.uv.new("UVMap")
    rings = []
    for z in (z0, z1):
        ring = []
        for i in range(seg + 1):
            a = -math.pi / 2 - math.pi + 2 * math.pi * i / seg
            ring.append(lb.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for i in range(seg):
        f = lb.faces.new((rings[0][i], rings[0][i + 1], rings[1][i + 1], rings[1][i]))
        for lp, (u, v) in zip(f.loops, ((i / seg, 0), ((i + 1) / seg, 0), ((i + 1) / seg, 1), (i / seg, 1))):
            lp[uv].uv = (u, v)
    lab = mesh_object(sc, name + "_label", lb, m_label, parent=root, col=col)

    # trigger sprayer head
    hb = bmesh.new()
    _append(hb, bm_transform(bm_cylinder(0.026, 0.03, 32), (0, 0, 0.275)), 0)       # collar
    _append(hb, bm_transform(bm_box(0.05, 0.12, 0.05, 0.012, 3), (0, -0.03, 0.31)), 0)   # head
    _append(hb, bm_transform(bm_cylinder(0.011, 0.03, 16), (0, -0.1, 0.315), (math.radians(90), 0, 0)), 0)  # nozzle
    hobj = mesh_object(sc, name + "_head", hb, m_head, parent=root, col=col)
    if outline:
        toon.outline(hobj, outline)
    tr = mesh_object(sc, name + "_trigger",
                     bm_limb((0, -0.07, 0.29), (0, -0.075, 0.22), 0.011, 0.009), m_trigger, parent=root, col=col)
    if outline:
        toon.outline(tr, outline)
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


# ====================================================================== cleaner's hand + cloth
def gloved_hand(sc, name="Cleaner", col=None):
    """Forearm in scrubs + nitrile glove + folded microfibre cloth.

    Built around the palm centre at origin; returns root empty. The cloth's
    underside sits at z=0 so place the root on top of the rail.
    """
    root = empty(sc, name, size=0.08, col=col)
    m_glove = toon.toon("CL_glove", C.GLOVE, "#2F78B8", rim=0.4, spec=0.6, spec_size=0.55)
    m_cloth = toon.toon("CL_cloth", C.CLOTH, "#D9A030", rim=0.2, threshold=0.35, three_tone=True, pattern="dots",
                        pattern_scale=60.0, pattern_strength=0.25)
    m_scrub = toon.toon("CL_scrubs", "#4FB3A9", "#2D7F77", rim=0.2)
    import bmesh as _b
    cl = bm_box(0.2, 0.15, 0.03, 0.012, 2)
    for v in cl.verts:  # drape the cloth over the rail
        v.co.z -= 1.8 * v.co.y ** 2
    bm_transform(cl, (0, 0, 0.018))
    cloth = mesh_object(sc, name + "_cloth", cl, m_cloth, parent=root, col=col)
    subsurf(cloth, 2, 2)
    toon.outline(cloth, 0.002)
    palm = bm_capsule(0.04, 0.06, 16, 8)
    for v in palm.verts:
        v.co.x *= 0.45   # becomes the vertical axis after the 90-degree turn below
    bm_transform(palm, (0, 0, 0.055), (0, math.radians(90), 0))
    hp = mesh_object(sc, name + "_glove", palm, m_glove, parent=root, col=col)
    subsurf(hp, 1, 2)
    toon.outline(hp, 0.002)
    for i in range(4):
        f = mesh_object(sc, f"{name}_finger{i}", bm_limb((-0.027 + i * 0.018, 0.03, 0.055),
                                                         (-0.029 + i * 0.019, 0.07, 0.028), 0.011, 0.009),
                        m_glove, parent=root, col=col)
        toon.outline(f, 0.0015)
    th = mesh_object(sc, name + "_thumb", bm_limb((-0.04, -0.01, 0.05), (-0.075, 0.02, 0.035), 0.012, 0.01),
                     m_glove, parent=root, col=col)
    toon.outline(th, 0.0015)
    wrist = mesh_object(sc, name + "_wrist", bm_limb((0.04, -0.03, 0.06), (0.2, -0.26, 0.22), 0.032, 0.045),
                        m_glove, parent=root, col=col)
    toon.outline(wrist, 0.002)
    sleeve = mesh_object(sc, name + "_sleeve", bm_limb((0.17, -0.22, 0.19), (0.45, -0.62, 0.5), 0.052, 0.06),
                         m_scrub, parent=root, col=col)
    toon.outline(sleeve, 0.003)
    return root


# ====================================================================== HUD countdown
def countdown_hud(sc, cam, f_in, f_start, f_end, f_out, dist=1.0, pos=(0.22, 0.09), col=None):
    """Camera-locked '5:00 -> 0:00' drying timer with a draining ring.

    Times are compressed: the 5-minute dry runs from f_start to f_end, then a
    check mark and 'READY' pop on. Everything stays a real 3D object, so it
    picks up motion blur and depth with the shot.
    """
    P = C.PALETTE
    hud = empty(sc, "HUD", (pos[0], pos[1], -dist), size=0.02, col=col)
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
    vals = list(range(300, -1, -15))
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
    key(hud, "scale", f_in + 9, (1, 1, 1))
    key(hud, "scale", f_out - 7, (1, 1, 1), "BACK", "EASE_IN")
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
