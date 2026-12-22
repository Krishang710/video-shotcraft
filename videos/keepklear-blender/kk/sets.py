"""Environments. One function per set; every shot that uses a set calls the
same builder, so the hospital in shot 1 is the hospital in shots 5 and 6.

Hospital corridor layout (metres):
  runs along +X from x=-6 to x=24, floor z=0, ceiling z=2.9
  rail wall at y=+1.4  (handrail centre y=1.32, z=0.92)
  door wall at y=-1.4
"""
import math

import bpy
from mathutils import Vector

from . import config as C
from . import toon
from .util import (lin, bm_box, bm_plane, bm_cylinder, bm_sphere, bm_capsule, bm_limb, bm_transform,
                   bm_torus, bm_lathe, mesh_object, area_light, point_light, sun, text, subsurf, collection)

RAIL_Y = 1.32
RAIL_Z = 0.92
RAIL_R = 0.024
WALL_Y = 1.4
X0, X1 = -6.0, 24.0


def _box(sc, name, size, loc, mat, bevel=0.0, col=None, line=0.0, rot=(0, 0, 0)):
    ob = mesh_object(sc, name, bm_transform(bm_box(*size, bevel=bevel), loc, rot), mat, smooth=bevel > 0, col=col)
    if line:
        toon.outline(ob, line)
    return ob


def _uv_quad(sc, name, pts, mat, col=None, nx=1):
    """Flat quad from 4 points; UV.y runs from the first edge to the opposite one."""
    import bmesh
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = c
    ob = mesh_object(sc, name, bm, mat, smooth=False, col=col)
    if hasattr(ob, "visible_shadow"):
        ob.visible_shadow = False
    return ob


def _leafy_plant(sc, name, loc, col, seed=0):
    """Pot plant with real leaf blades."""
    import bmesh
    import random
    rnd = random.Random(seed)
    m_a = toon.toon("H_leaf_a", "#56B26B", "#2A7A57", rim=0.0, threshold=0.25)
    m_b = toon.toon("H_leaf_b", "#86CF7A", "#3F9A62", rim=0.0, threshold=0.25)
    m_pot = toon.toon("H_pot", "#FFFFFF", "#B9C6DA", rim=0.0, threshold=0.25)
    m_soil = toon.flat("H_soil", "#6B4B3A")
    pot = mesh_object(sc, name + "_pot", bm_transform(bm_lathe([(0.11, 0), (0.125, 0.01), (0.165, 0.36), (0.175, 0.365),
                                                                (0.175, 0.40), (0.15, 0.40)], 32), loc), m_pot, col=col)
    toon.outline(pot, 0.004, "#4A5675")
    mesh_object(sc, name + "_soil", bm_transform(bm_cylinder(0.15, 0.01, 24), Vector(loc) + Vector((0, 0, 0.385))), m_soil,
                col=col)
    for part, mat in ((0, m_a), (1, m_b)):
        bm = bmesh.new()
        for i in range(15):
            az = rnd.uniform(0, 2 * math.pi)
            ln, wd, up = rnd.uniform(0.45, 0.85), rnd.uniform(0.045, 0.075), rnd.uniform(1.1, 2.6)
            d = Vector((math.cos(az), math.sin(az), 0))
            side = Vector((-d.y, d.x, 0))
            prev = None
            for k in range(9):
                t = k / 8
                r = ln * t * (0.35 + 0.35 * t)
                z = 0.38 + ln * (t * up * 0.62 - t * t * (up * 0.62 - 0.45))
                w = wd * math.sin(math.pi * min(1, 0.12 + t * 0.88)) ** 0.8 + 0.001
                c = Vector(loc) + d * r + Vector((0, 0, z))
                row = [bm.verts.new(c - side * w), bm.verts.new(c - Vector((0, 0, w * 0.35))), bm.verts.new(c + side * w)]
                if prev:
                    for j in (0, 1):
                        bm.faces.new((prev[j], prev[j + 1], row[j + 1], row[j]))
                prev = row
        ob = mesh_object(sc, f"{name}_leaves_{part}", bm, mat, col=col)
        toon.outline(ob, 0.0025, "#1D4A3C")


def hospital(sc, coated=False, lights=True, detail=True):
    """Modern hospital corridor in late-morning light, painted like an anime
    background: soft gradients, polished floor, sun patches, glowing windows.
    Returns dict with the rail and key objects."""
    col = collection(sc, "SET_Hospital")
    P = C.PALETTE
    sc.eevee.use_raytracing = True          # floor reflections
    if hasattr(sc.eevee, "ray_tracing_options"):
        sc.eevee.ray_tracing_options.trace_max_roughness = 0.35
    m_floor = toon.toon("H_floor", "#DCE8EE", "#A6BCD0", rim=0.0, threshold=0.18, wash=0.05, tiles=0.6, gloss=0.42)
    m_stripe = toon.toon("H_stripe", P["floor_stripe"], "#4E9CCB", rim=0.0, threshold=0.18, gloss=0.35)
    m_wall = toon.toon("H_wall", "#FBF7EF", "#C3CDE4", rim=0.0, threshold=0.14, grad=(0.9, 2.9, "#DCE9F2"), wash=0.05)
    m_band = toon.toon("H_band", "#A9DDD6", "#7DB4C0", rim=0.0, threshold=0.14, grad=(0.0, 1.0, "#B5D3E2"), wash=0.06)
    m_ceil = toon.toon("H_ceil", "#F4F8FB", "#CBD7E8", rim=0.0, threshold=0.08)
    m_grid = toon.flat("H_ceilgrid", "#C2CFDE")
    m_panel = toon.flat("H_lightpanel", "#FFFFFF", 1.7)
    m_steel = _rail_steel()
    m_bumper = toon.toon("H_bumper", "#FFFFFF", "#C4D0E2", rim=0.0, threshold=0.2)
    m_trim = toon.toon("H_trim", "#6FB7B5", "#4B8A97", rim=0.0, threshold=0.14)
    m_door = toon.toon("H_door", "#8CC3DA", "#5C93B8", rim=0.0, threshold=0.18, grad=(0.0, 2.1, "#C4DCEB"))
    m_doorin = toon.toon("H_doorin", "#7BB4CE", "#5388AC", rim=0.0, threshold=0.18)
    m_frame = toon.toon("H_frame", "#F2F5F8", "#B6C3D8", rim=0.0, threshold=0.2)
    m_glass = toon.flat("H_glass", "#CFEEFB", 1.0)
    m_glint = toon.flat("H_glint", "#FFFFFF", 1.15)
    m_window = toon.flat("H_window", "#FFFFFF", 1.7)
    m_sign = toon.flat("H_sign", P["kk_blue"])
    m_white = toon.flat("H_white", "#FFFFFF")
    m_chair = toon.toon("H_chair", "#F2A65A", "#C46F45", rim=0.0, threshold=0.2)
    m_paper = [toon.toon(f"H_paper_{i}", c, d, rim=0.0, threshold=0.14)
               for i, (c, d) in enumerate((("#FFFFFF", "#C6D0E4"), ("#FFE9A8", "#D8B878"), ("#BFE6F7", "#8DB9D6"),
                                           ("#FFC9C2", "#D7959B")))]
    m_cork = toon.toon("H_cork", "#D9B98C", "#A98A78", rim=0.0, threshold=0.14, wash=0.1)
    L = X1 - X0
    cx = (X0 + X1) / 2
    out = {"collection": col}
    ink = "#5B6B8C"

    def box(name, size, loc, mat, bevel=0.0, line=0.0, rot=(0, 0, 0)):
        ob = _box(sc, name, size, loc, mat, bevel=bevel, col=col, rot=rot)
        if line:
            toon.outline(ob, line, ink)
        return ob

    box("floor", (L, 2 * WALL_Y, 0.02), (cx, 0, -0.01), m_floor)
    for y in (-0.95, 0.95):
        box(f"floor_stripe_{y}", (L, 0.05, 0.004), (cx, y, 0.0), m_stripe)
    box("ceiling", (L, 2 * WALL_Y, 0.04), (cx, 0, 2.92), m_ceil)
    for i in range(int(L / 1.25) + 1):
        box(f"ceil_line_{i}", (0.012, 2 * WALL_Y, 0.01), (X0 + 1.25 * i, 0, 2.898), m_grid)
    for y in (-0.7, 0.7):
        box(f"ceil_long_{y}", (L, 0.012, 0.01), (cx, y, 2.898), m_grid)
    for side, y in (("rail", WALL_Y), ("door", -WALL_Y)):
        s = 1 if y > 0 else -1
        box(f"wall_{side}", (L, 0.04, 2.9), (cx, y + 0.02 * s, 1.45), m_wall)
        box(f"wall_band_{side}", (L, 0.02, 1.02), (cx, y, 0.51), m_band)
        box(f"wall_trim_{side}", (L, 0.03, 0.035), (cx, y - 0.004 * s, 1.03), m_trim)
        box(f"skirting_{side}", (L, 0.04, 0.11), (cx, y - 0.01 * s, 0.055), m_frame, line=0.002)
        box(f"cornice_{side}", (L, 0.05, 0.05), (cx, y - 0.015 * s, 2.875), m_frame)

    for i, x in enumerate([X0 + 1.5 + 2.5 * k for k in range(int(L / 2.5))]):
        box(f"panel_frame_{i}", (1.28, 0.68, 0.02), (x, 0, 2.897), m_grid)
        box(f"panel_{i}", (1.2, 0.6, 0.02), (x, 0, 2.89), m_panel)
        if lights and i % 2 == 0:
            area_light(sc, f"ceiling_light_{i}", (x, 0, 2.85), (x, 0, 0), power=150, size=1.2, size_y=0.6,
                       color="#F4FAFF", shadow=False)
    # both ends are windows full of light
    box("end_window", (0.05, 2.7, 2.7), (X1 - 0.02, 0, 1.45), m_window)
    box("end_wall_start", (0.05, 2.8, 2.9), (X0, 0, 1.45), m_wall)
    box("start_window", (0.05, 2.0, 1.9), (X0 + 0.03, 0, 1.55), m_window)
    for y in (-0.5, 0.5):
        for x in (X0 + 0.07, X1 - 0.06):
            box(f"mullion_{x:.0f}_{y}", (0.04, 0.05, 2.7), (x, y, 1.45), m_frame)
    for x in (X0 + 0.07, X1 - 0.06):
        box(f"transom_{x:.0f}", (0.04, 2.7, 0.05), (x, 0, 1.7), m_frame)

    # painted sunlight: slanted window patches on the rail wall and floor, beams in the air
    m_sunp = toon.light_shape("H_sunpatch", "#FFDFA6", 0.13, (0.0, 2.2))
    m_beam = toon.light_shape("H_beam", "#FFEBC4", 0.075, (0.05, 1.0))
    for i, x in enumerate((-2.2, 1.3, 4.8, 8.3, 11.8, 15.3, 18.8)):
        for k in range(2):
            dx = x + k * 0.62
            _uv_quad(sc, f"sun_floor_{i}_{k}", [(dx + 0.1, 1.38, 0.004), (dx + 0.64, 1.38, 0.004),
                                               (dx + 0.14, -0.5, 0.004), (dx - 0.40, -0.5, 0.004)], m_sunp, col)
            y = WALL_Y - 0.026
            _uv_quad(sc, f"sun_wall_{i}_{k}", [(dx + 0.1, y, 0.12), (dx + 0.64, y, 0.12),
                                              (dx + 1.24, y, 2.35), (dx + 0.70, y, 2.35)], m_sunp, col)
        _uv_quad(sc, f"beam_{i}", [(x + 1.9, -1.35, 2.85), (x + 0.6, -1.35, 2.85), (x - 0.5, 1.3, 0.05), (x + 1.0, 1.3, 0.05)],
                 m_beam, col)

    # handrail with brackets + bumper strip behind it
    rail = mesh_object(sc, "HANDRAIL", bm_transform(bm_cylinder(RAIL_R, L, 48), (cx, RAIL_Y, RAIL_Z),
                                                    (0, math.radians(90), 0)), m_steel, col=col)
    toon.outline(rail, 0.0022, "#3F4C6B")
    out["rail"] = rail
    b = box("bumper", (L, 0.03, 0.15), (cx, WALL_Y - 0.015, RAIL_Z - 0.01), m_bumper, bevel=0.01, line=0.0015)
    for i, x in enumerate([X0 + 0.55 + 1.5 * k for k in range(int(L / 1.5))]):
        br = bm_limb((x, RAIL_Y, RAIL_Z - 0.012), (x, RAIL_Y + 0.012, RAIL_Z - 0.052), 0.0085, 0.0085)
        ob = mesh_object(sc, f"bracket_{i}", br, m_steel, col=col)
        toon.outline(ob, 0.0015, "#3F4C6B")
        ob = mesh_object(sc, f"bracket_arm_{i}", bm_limb((x, RAIL_Y + 0.012, RAIL_Z - 0.052), (x, WALL_Y - 0.03, RAIL_Z - 0.055),
                                                         0.0085, 0.0085), m_steel, col=col)
        toon.outline(ob, 0.0015, "#3F4C6B")
        mesh_object(sc, f"bracket_plate_{i}", bm_transform(bm_cylinder(0.026, 0.008, 24), (x, WALL_Y - 0.034, RAIL_Z - 0.055),
                                                           (math.radians(90), 0, 0)), m_steel, col=col)

    # doors on the opposite wall, numbered rooms
    for i, x in enumerate([X0 + 3 + 5 * k for k in range(6)]):
        y = -WALL_Y + 0.02
        box(f"door_frame_{i}", (1.3, 0.06, 2.25), (x, y, 1.125), m_frame, line=0.003)
        box(f"door_{i}", (1.1, 0.07, 2.1), (x, y, 1.05), m_door, bevel=0.008, line=0.002)
        box(f"door_kick_{i}", (1.0, 0.075, 0.28), (x, y, 0.2), m_steel)
        box(f"door_inset_{i}", (0.86, 0.075, 0.5), (x, y, 0.68), m_doorin)
        box(f"door_win_frame_{i}", (0.30, 0.078, 0.74), (x + 0.28, y, 1.5), m_frame)
        box(f"door_win_{i}", (0.22, 0.08, 0.66), (x + 0.28, y, 1.5), m_glass)
        _uv_quad(sc, f"door_glint_{i}", [(x + 0.20, y + 0.042, 1.3), (x + 0.26, y + 0.042, 1.3), (x + 0.37, y + 0.042, 1.72),
                                         (x + 0.31, y + 0.042, 1.72)], m_glint, col)
        box(f"door_handle_{i}", (0.16, 0.05, 0.022), (x - 0.4, y + 0.06, 1.02), m_steel, bevel=0.008, line=0.0012)
        box(f"door_sign_{i}", (0.32, 0.02, 0.14), (x + 0.86, y + 0.01, 1.6), m_sign, bevel=0.004)
        text(sc, f"door_num_{i}", f"B{12 + i}", 0.085, (x + 0.86, y + 0.024, 1.6),
             (math.radians(90), 0, math.radians(180)), m_white, col=col)

    if detail:
        for i, x in enumerate((4.0, 14.0)):
            box(f"hang_sign_{i}", (0.05, 1.5, 0.3), (x, 0, 2.5), m_sign, bevel=0.01)
            for s in (1, -1):
                text(sc, f"hang_text_{i}_{s}", "WARD B", 0.14, (x + 0.03 * s, 0, 2.5),
                     (math.radians(90), 0, math.radians(90 * s)), m_white, col=col)
            for y in (-0.6, 0.6):
                box(f"hang_rod_{i}_{y}", (0.01, 0.01, 0.24), (x, y, 2.77), m_steel)
        # notice boards on the rail wall: cork, papers, pins
        import random
        rnd = random.Random(3)
        for i, x in enumerate((-2.0, 0.6, 5.6, 9.2, 13.0, 18.5)):
            box(f"board_{i}", (1.1, 0.03, 0.72), (x, WALL_Y - 0.015, 1.72), m_frame, bevel=0.006, line=0.002)
            box(f"cork_{i}", (1.02, 0.03, 0.64), (x, WALL_Y - 0.02, 1.72), m_cork)
            for k in range(6):
                w, h = rnd.uniform(0.17, 0.26), rnd.uniform(0.2, 0.28)
                px, pz = x - 0.33 + (k % 3) * 0.33 + rnd.uniform(-.02, .02), 1.57 + (k // 3) * 0.3
                box(f"paper_{i}_{k}", (w, 0.004, h), (px, WALL_Y - 0.038, pz), m_paper[rnd.randrange(4)], line=0.001,
                    rot=(0, rnd.uniform(-0.06, 0.06), 0))
                for q in range(4):
                    box(f"line_{i}_{k}_{q}", (w * rnd.uniform(0.4, 0.75), 0.002, 0.009),
                        (px - 0.005, WALL_Y - 0.0415, pz + 0.06 - q * 0.032), m_grid)
                mesh_object(sc, f"pin_{i}_{k}", bm_transform(bm_sphere(0.008, 10, 6), (px, WALL_Y - 0.045, pz + h / 2 - 0.018)),
                            toon.flat("H_pin", "#E4574F"), col=col)
        # hand-sanitiser station and wall clock
        for i, x in enumerate((3.05, 11.2)):
            box(f"sani_{i}", (0.13, 0.1, 0.25), (x, WALL_Y - 0.05, 1.38), m_bumper, bevel=0.02, line=0.002)
            box(f"sani_win_{i}", (0.06, 0.102, 0.09), (x, WALL_Y - 0.052, 1.41), toon.flat("H_gel", "#9BDCF5"))
            box(f"sani_lever_{i}", (0.09, 0.07, 0.015), (x, WALL_Y - 0.075, 1.27), m_sign, bevel=0.004)
        for x in (7.4, 16.0):
            rot = (math.radians(90), 0, 0)
            ob = mesh_object(sc, f"clock_{x}", bm_transform(bm_cylinder(0.17, 0.04, 48), (x, WALL_Y - 0.02, 2.2), rot), m_bumper,
                             col=col)
            toon.outline(ob, 0.004, "#33425F")
            for a, ln, w in ((40, 0.09, 0.014), (150, 0.13, 0.009)):
                r = math.radians(a)
                box(f"hand_{x}_{a}", (w, 0.004, ln), (x + math.sin(r) * ln / 2, WALL_Y - 0.043, 2.2 + math.cos(r) * ln / 2),
                    m_sign, rot=(0, r, 0))
        # waiting chairs + plants on the door wall
        for i, x0 in enumerate((4.6, 14.6)):
            for k in range(3):
                x = x0 + k * 0.56
                box(f"seat_{i}_{k}", (0.48, 0.45, 0.05), (x, -WALL_Y + 0.34, 0.45), m_chair, bevel=0.02, line=0.003)
                box(f"back_{i}_{k}", (0.48, 0.05, 0.40), (x, -WALL_Y + 0.12, 0.72), m_chair, bevel=0.02, line=0.003,
                    rot=(math.radians(10), 0, 0))
            box(f"seat_bar_{i}", (1.6, 0.05, 0.05), (x0 + 0.56, -WALL_Y + 0.34, 0.39), m_steel)
            for dx in (0.0, 1.12):
                box(f"seat_leg_{i}_{dx}", (0.04, 0.36, 0.38), (x0 + dx, -WALL_Y + 0.34, 0.19), m_steel)
        for i, x in enumerate((-1.2, 6.9, 12.6, 21.0)):
            _leafy_plant(sc, f"plant_{i}", (x, -WALL_Y + 0.28, 0), col, seed=i)

    if coated:
        out["coating"] = coating(sc, X0 + 0.2, X1 - 0.2, col=col)
    return out


def _rail_steel():
    """Brushed steel with crisp view-fixed highlight bands (no lamps needed)."""
    name = "H_steel"
    if name in toon._cache:
        return toon._cache[name]
    mat = bpy.data.materials.new(name)
    nt, N, Lk = toon._nodes(mat)
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    Lk.new(geo.outputs["Normal"], sep.inputs[0])
    m = N.new("ShaderNodeMapRange")
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = -1.0, 1.0
    Lk.new(sep.outputs["Z"], m.inputs["Value"])
    c = lin
    col = toon._ramp(N, Lk, m.outputs["Result"], [
        (0.0, c("#8FA3BF")), (0.12, c("#5F6F8E")), (0.30, c("#76879F")), (0.50, c("#A9B8CA")), (0.66, c("#C5D1DE")),
        (0.74, c("#FFFFFF")), (0.84, c("#FFFFFF")), (0.90, c("#CFDAE6")), (1.0, c("#E3EAF2"))], "LINEAR")
    col = toon._mix_rgb(N, Lk, 1.0, col, toon.mood(N, Lk, "kk_lit"), "MULTIPLY")
    em = N.new("ShaderNodeEmission")
    Lk.new(col, em.inputs["Color"])
    o = N.new("ShaderNodeOutputMaterial")
    Lk.new(em.outputs[0], o.inputs["Surface"])
    toon._cache[name] = mat
    return mat


def coating(sc, x_start, x_end, name="COATING", col=None):
    """Thin glossy shell around the rail = the Keep Klear coat.

    Origin sits at x_start so animating scale.x 0->1 'paints' it along the rail.
    Its 'glow' is a keyable emission value: mat.node_tree.nodes['GLOW'].
    """
    ln = x_end - x_start
    bm = bm_transform(bm_cylinder(RAIL_R * 1.18, ln, 32), (ln / 2, 0, 0), (0, math.radians(90), 0))
    mat = bpy.data.materials.new(name + "_MAT")
    mat.use_nodes = True
    nt = mat.node_tree
    N, Lk = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    lw = N.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    Lk.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    glow = N.new("ShaderNodeValue")
    glow.name = "GLOW"
    glow.outputs[0].default_value = 0.0
    add = N.new("ShaderNodeMath")
    add.operation = "ADD"
    bw = N.new("ShaderNodeRGBToBW")
    Lk.new(ramp.outputs["Color"], bw.inputs["Color"])
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.30
    Lk.new(bw.outputs["Val"], mul.inputs[0])
    Lk.new(mul.outputs[0], add.inputs[0])
    Lk.new(glow.outputs[0], add.inputs[1])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(C.PALETTE["kk_sky"])
    em.inputs["Strength"].default_value = 1.6
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    clamp = N.new("ShaderNodeClamp")
    Lk.new(add.outputs[0], clamp.inputs["Value"])
    Lk.new(clamp.outputs[0], mix.inputs["Fac"])
    Lk.new(tr.outputs[0], mix.inputs[1])
    Lk.new(em.outputs[0], mix.inputs[2])
    out = N.new("ShaderNodeOutputMaterial")
    Lk.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    ob = mesh_object(sc, name, bm, mat, col=col)
    ob.location = (x_start, RAIL_Y, RAIL_Z)
    return ob


def bedroom(sc):
    """Jake's bedroom at night: bed against a wall, nightstand, lamp, window."""
    col = collection(sc, "SET_Bedroom")
    m_wall = toon.toon("B_wall", "#B9C6E4", "#7D8DB8", rim=0.0, threshold=0.3)
    m_floor = toon.toon("B_floor", C.PALETTE["wood"], "#8C6440", rim=0.0, threshold=0.3)
    m_frame = toon.toon("B_bedframe", "#F0E6DA", "#B9A992", rim=0.1, threshold=0.3)
    m_sheet = toon.toon("B_sheet", "#FFFFFF", "#AEB9D6", rim=0.15, threshold=0.3)
    m_duvet = toon.toon("B_duvet", "#6FA0E6", "#4A67B8", rim=0.0, threshold=0.3)
    m_pillow = toon.toon("B_pillow", "#FFFFFF", "#B8C3DD", rim=0.15, threshold=0.3)
    m_stand = toon.toon("B_stand", "#E7D3B8", "#A98E6A", rim=0.1, threshold=0.3)
    m_lamp = toon.flat("B_lampshade", "#FFE2A8", 1.5)
    m_win = toon.flat("B_window", "#2C3E7A", 1.0)
    m_moon = toon.flat("B_moon", "#FFF6D5", 2.0)
    m_curtain = toon.toon("B_curtain", "#FFFFFF", "#C4CCE0", rim=0.1, threshold=0.3)
    m_tissue = toon.toon("B_tissue", "#FFFFFF", "#C9D1E2", rim=0.1)
    m_box = toon.toon("B_tissuebox", "#F49AC1", "#C0628D", rim=0.1)
    m_glass = toon.flat("B_water", "#CFEFFF", 1.0, alpha=0.6)
    out = {"collection": col}

    _box(sc, "floor", (8, 8, 0.02), (0, 0, -0.01), m_floor, col=col)
    _box(sc, "wall_back", (8, 0.05, 3), (0, 1.3, 1.5), m_wall, col=col)
    _box(sc, "wall_side", (0.05, 8, 3), (-1.6, 0, 1.5), m_wall, col=col)
    # bed: head against back wall (y=+1.3), runs toward -Y
    _box(sc, "bed_base", (1.5, 2.2, 0.35), (0, 0.15, 0.25), m_frame, bevel=0.03, col=col, line=0.004)
    _box(sc, "headboard", (1.6, 0.08, 1.0), (0, 1.25, 0.6), m_frame, bevel=0.03, col=col, line=0.004)
    _box(sc, "mattress", (1.42, 2.1, 0.2), (0, 0.15, 0.52), m_sheet, bevel=0.06, col=col)
    pb = bm_box(0.78, 0.50, 0.20, 0.09, 4)
    for v in pb.verts:       # plump middle, pinched corners, dent under the head
        e = (abs(v.co.x) / 0.39) ** 4 * (abs(v.co.y) / 0.25) ** 4
        v.co.x *= 1 + 0.07 * e
        v.co.y *= 1 + 0.09 * e
        if v.co.z > 0:
            v.co.z -= 0.045 * math.exp(-((v.co.x / 0.14) ** 2) - (v.co.y / 0.16) ** 2)
    pil = mesh_object(sc, "pillow", bm_transform(pb, (0, 0.95, 0.70)), m_pillow, col=col)
    subsurf(pil, 1, 2)
    toon.outline(pil, 0.004)
    out["pillow"] = pil
    # duvet: grid with soft lumps where the body is; covers to the chest
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=40, y_segments=50, size=0.5)
    for v in bm.verts:
        x, y = v.co.x * 1.6, v.co.y * 1.75
        body = math.exp(-((x / 0.40) ** 2)) * 0.40
        legs = math.exp(-(((abs(x) - 0.12) / 0.11) ** 2)) * 0.04 if y < -0.2 else 0
        fold = 0.012 * math.sin(y * 9 + x * 3)
        drape = -0.25 * max(0.0, (abs(x) - 0.72) / 0.1) if abs(x) > 0.72 else 0.0
        turned = 0.022 if y > 0.62 else 0.0
        v.co = Vector((x, y, 0.64 + body + legs + fold + drape + turned))
    bmesh.ops.transform(bm, matrix=__import__("mathutils").Matrix.Translation((0, -0.24, 0)), verts=bm.verts)
    duvet = mesh_object(sc, "duvet", bm, [m_duvet, m_sheet, toon.toon("B_duvet_line", "#A9C6F5", "#6F8BD0", rim=0.0,
                                                                     threshold=0.3)], col=col)
    for p in duvet.data.polygons:        # turned-down sheet at the top, thin woven stripes below
        row = p.index // 40
        p.material_index = 1 if row >= 43 else 2 if row in (39, 41) or row % 8 == 0 else 0
    sol = duvet.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.03
    subsurf(duvet, 1, 2)
    toon.outline(duvet, 0.005)
    out["duvet"] = duvet

    # nightstand, lamp, tissues, water
    _box(sc, "nightstand", (0.5, 0.45, 0.55), (1.15, 0.95, 0.275), m_stand, bevel=0.02, col=col, line=0.004)
    mesh_object(sc, "lamp_base", bm_transform(bm_cylinder(0.06, 0.3, 16), (1.25, 1.05, 0.7)), m_frame, col=col)
    shade = mesh_object(sc, "lamp_shade", bm_transform(bm_cylinder(0.17, 0.22, 24, True, 0.11), (1.25, 1.05, 0.92)),
                        m_lamp, col=col)
    toon.outline(shade, 0.004)
    out["lamp"] = point_light(sc, "lamp_light", (1.25, 1.05, 0.9), power=60, color="#FFC77A", radius=0.1)
    _box(sc, "tissue_box", (0.22, 0.12, 0.1), (1.05, 0.85, 0.6), m_box, bevel=0.01, col=col, line=0.003)
    tis = mesh_object(sc, "tissue", bm_transform(bm_sphere(0.04, 12, 8, (1, 0.6, 1.2)), (1.05, 0.85, 0.68)), m_tissue,
                      col=col)
    for i, (x, y) in enumerate(((0.75, 0.6), (0.82, 0.35), (-0.9, -0.2))):
        ob = mesh_object(sc, f"used_tissue_{i}", bm_transform(bm_sphere(0.05, 10, 8, (1, 0.9, 0.6)), (x, y, 0.03)),
                         m_tissue, col=col)
        toon.outline(ob, 0.003)
    mesh_object(sc, "glass", bm_transform(bm_cylinder(0.035, 0.12, 16, True, 0.03), (1.32, 0.8, 0.61)), m_glass, col=col)

    # window + moon + curtain (the curtain is also the wipe-out of the shot)
    _box(sc, "window", (0.05, 1.1, 1.2), (-1.57, -0.6, 1.6), m_win, col=col)
    mesh_object(sc, "moon", bm_transform(bm_sphere(0.09, 16, 8, (0.2, 1, 1)), (-1.55, -0.3, 1.9)), m_moon, col=col)
    for i, y in enumerate((-1.25, 0.05)):
        cu = mesh_object(sc, f"curtain_{i}", bm_transform(bm_box(0.08, 0.35, 2.2, 0.03), (-1.5, y, 1.5)), m_curtain,
                         col=col)
        toon.outline(cu, 0.004)
    # moonlight + lamp + cool fill
    sun(sc, "moonlight", (55, 0, -120), strength=1.6, color="#9DB4FF")
    area_light(sc, "fill", (0, -2.5, 2.5), (0, 0.5, 0.6), power=120, size=2.0, color="#C9D6FF")
    return out


def studio(sc, top="#CFE6FF", bottom="#F3F9FF"):
    """Clean product studio: gradient sweep background + pedestal."""
    col = collection(sc, "SET_Studio")
    toon.gradient_world(sc, top, bottom)
    m_ped = toon.toon("S_pedestal", "#FFFFFF", "#C6DDEA", rim=0.3, rim_color=C.PALETTE["kk_sky"], threshold=0.3)
    m_ring = toon.flat("S_ring", C.PALETTE["kk_sky"], 2.0)
    m_floor = _studio_floor_material(bottom)
    out = {"collection": col}
    out["floor"] = mesh_object(sc, "studio_floor", bm_transform(bm_cylinder(60, 0.02, 64), (0, 0, -0.01)), m_floor,
                               col=col)
    ped = mesh_object(sc, "pedestal", bm_transform(bm_cylinder(0.45, 0.3, 64), (0, 0, 0.15)), m_ped, col=col)
    toon.outline(ped, 0.004)
    out["pedestal"] = ped
    out["ped_ring"] = mesh_object(sc, "pedestal_ring", bm_transform(bm_torus(0.455, 0.008, 96, 8), (0, 0, 0.3)),
                                  m_ring, col=col)
    return out


def _studio_floor_material(color):
    """Cel-shaded floor (keeps contact shadows) that fades out radially, so it
    melts into the gradient background with no visible horizon line."""
    name = "S_floor_" + color.lstrip("#")
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, Lk = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    diff = N.new("ShaderNodeBsdfDiffuse")
    s2r = N.new("ShaderNodeShaderToRGB")
    Lk.new(diff.outputs[0], s2r.inputs[0])
    bw = N.new("ShaderNodeRGBToBW")
    Lk.new(s2r.outputs[0], bw.inputs[0])
    shade = N.new("ShaderNodeValToRGB")
    shade.color_ramp.interpolation = "CONSTANT"
    shade.color_ramp.elements[0].color = lin("#B5D6E8")
    shade.color_ramp.elements[1].position = 0.05
    shade.color_ramp.elements[1].color = lin(color)
    Lk.new(bw.outputs[0], shade.inputs[0])
    em = N.new("ShaderNodeEmission")
    Lk.new(shade.outputs[0], em.inputs[0])
    tc = N.new("ShaderNodeTexCoord")
    ln = N.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    Lk.new(tc.outputs["Object"], ln.inputs[0])
    fade = N.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 1.2
    fade.inputs["From Max"].default_value = 5.0
    fade.inputs["To Min"].default_value = 1.0
    fade.inputs["To Max"].default_value = 0.0
    Lk.new(ln.outputs["Value"], fade.inputs["Value"])
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    Lk.new(fade.outputs[0], mix.inputs["Fac"])
    Lk.new(tr.outputs[0], mix.inputs[1])
    Lk.new(em.outputs[0], mix.inputs[2])
    out = N.new("ShaderNodeOutputMaterial")
    Lk.new(mix.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat
