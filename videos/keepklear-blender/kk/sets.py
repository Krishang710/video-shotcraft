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


def hospital(sc, coated=False, lights=True, detail=True):
    """Modern hospital corridor. Returns dict with the rail and key objects."""
    col = collection(sc, "SET_Hospital")
    P = C.PALETTE
    m_floor = toon.toon("H_floor", P["floor"], "#A9B6BB", rim=0.0, threshold=0.3)
    m_stripe = toon.flat("H_stripe", P["floor_stripe"])
    m_wall = toon.toon("H_wall", P["wall"], "#C9D3D8", rim=0.0, threshold=0.25)
    m_band = toon.toon("H_band", P["wall_band"], "#93C3BE", rim=0.0, threshold=0.25)
    m_ceil = toon.toon("H_ceil", P["ceiling"], "#D5DDE2", rim=0.0, threshold=0.15)
    m_panel = toon.flat("H_lightpanel", "#FFFFFF", 2.0)
    m_steel = toon.toon("H_steel", P["steel"], "#7D8A93", rim=0.4, spec=0.9, spec_size=0.45, threshold=0.35)
    m_bumper = toon.toon("H_bumper", "#FFFFFF", "#CBD5DB", rim=0.1, threshold=0.3)
    m_door = toon.toon("H_door", P["door"], "#5F8FA4", rim=0.1, threshold=0.3)
    m_frame = toon.toon("H_frame", "#DDE5EA", "#A9B6BD", rim=0.1, threshold=0.3)
    m_glass = toon.flat("H_glass", "#BFE6F7", 1.0)
    m_window = toon.flat("H_window", "#E9F7FF", 1.6)
    m_sign = toon.flat("H_sign", C.PALETTE["kk_blue"])
    m_white = toon.flat("H_white", "#FFFFFF")
    m_plant = toon.toon("H_plant", "#5DBB63", "#2F7D3B", rim=0.2)
    m_pot = toon.toon("H_pot", "#F2F2F2", "#B8C2C8", rim=0.2)
    L = X1 - X0
    cx = (X0 + X1) / 2
    out = {"collection": col}

    _box(sc, "floor", (L, 2 * WALL_Y, 0.02), (cx, 0, -0.01), m_floor, col=col)
    for y in (-0.95, 0.95):
        _box(sc, f"floor_stripe_{y}", (L, 0.06, 0.004), (cx, y, 0.002), m_stripe, col=col)
    _box(sc, "ceiling", (L, 2 * WALL_Y, 0.04), (cx, 0, 2.92), m_ceil, col=col)
    for side, y in (("rail", WALL_Y), ("door", -WALL_Y)):
        s = 1 if y > 0 else -1
        _box(sc, f"wall_{side}", (L, 0.04, 2.9), (cx, y + 0.02 * s, 1.45), m_wall, col=col)
        _box(sc, f"wall_band_{side}", (L, 0.02, 1.0), (cx, y - 0.0 * s, 0.5), m_band, col=col)
        _box(sc, f"skirting_{side}", (L, 0.03, 0.1), (cx, y - 0.01 * s, 0.05), m_frame, col=col)

    # ceiling light panels + a few real lights
    for i, x in enumerate([X0 + 1.5 + 2.5 * k for k in range(int(L / 2.5))]):
        _box(sc, f"panel_{i}", (1.2, 0.6, 0.02), (x, 0, 2.895), m_panel, col=col)
        if lights and i % 2 == 0:
            lt = area_light(sc, f"ceiling_light_{i}", (x, 0, 2.85), (x, 0, 0), power=260, size=1.2, size_y=0.6,
                            color="#F4FAFF")
            lt.data.shadow_soft_size = 0.5
    # back window (bright backlight at the far end)
    _box(sc, "end_window", (0.05, 2.6, 2.2), (X1 - 0.02, 0, 1.4), m_window, col=col)
    _box(sc, "end_wall_start", (0.05, 2.8, 2.9), (X0, 0, 1.45), m_wall, col=col)

    # handrail with brackets + bumper strip behind it
    rail = mesh_object(sc, "HANDRAIL", bm_transform(bm_cylinder(RAIL_R, L, 32), (cx, RAIL_Y, RAIL_Z),
                                                    (0, math.radians(90), 0)), m_steel, col=col)
    toon.outline(rail, 0.004)
    out["rail"] = rail
    _box(sc, "bumper", (L, 0.03, 0.16), (cx, WALL_Y - 0.015, RAIL_Z - 0.01), m_bumper, bevel=0.01, col=col)
    for i, x in enumerate([X0 + 0.75 + 1.5 * k for k in range(int(L / 1.5))]):
        b = mesh_object(sc, f"bracket_{i}", bm_limb((x, RAIL_Y, RAIL_Z - 0.01), (x, WALL_Y - 0.03, RAIL_Z - 0.06),
                                                    0.009, 0.012), m_steel, col=col)

    # doors on the opposite wall, numbered rooms
    for i, x in enumerate([X0 + 3 + 5 * k for k in range(6)]):
        y = -WALL_Y + 0.02
        _box(sc, f"door_frame_{i}", (1.3, 0.06, 2.25), (x, y, 1.125), m_frame, col=col)
        _box(sc, f"door_{i}", (1.1, 0.07, 2.1), (x, y, 1.05), m_door, bevel=0.01, col=col, line=0.003)
        _box(sc, f"door_win_{i}", (0.22, 0.08, 0.55), (x + 0.3, y, 1.5), m_glass, col=col)
        _box(sc, f"door_handle_{i}", (0.14, 0.05, 0.025), (x - 0.4, y + 0.06, 1.0), m_steel, bevel=0.008, col=col)
        _box(sc, f"door_sign_{i}", (0.3, 0.02, 0.12), (x + 0.85, y + 0.03, 1.6), m_sign, col=col)
        text(sc, f"door_num_{i}", f"B{12 + i}", 0.075, (x + 0.85, y + 0.045, 1.6),
             (math.radians(90), 0, math.radians(180)), m_white, col=col)

    if detail:
        # hanging wayfinding sign
        for i, x in enumerate((4.0, 14.0)):
            _box(sc, f"hang_sign_{i}", (0.05, 1.3, 0.28), (x, 0, 2.55), m_sign, bevel=0.01, col=col)
            text(sc, f"hang_text_{i}", "WARD B", 0.13, (x + 0.03, 0, 2.55),
                 (math.radians(90), 0, math.radians(90)), m_white, col=col)
            for y in (-0.5, 0.5):
                _box(sc, f"hang_rod_{i}_{y}", (0.01, 0.01, 0.2), (x, y, 2.79), m_steel, col=col)
        # notice boards / art on the rail wall
        for i, x in enumerate((1.5, 7.5, 12.0, 18.5)):
            _box(sc, f"art_{i}", (0.9, 0.02, 0.6), (x, WALL_Y - 0.01, 1.75), m_frame, col=col)
            _box(sc, f"art_in_{i}", (0.8, 0.02, 0.5), (x, WALL_Y - 0.02, 1.75),
                 toon.flat(f"H_art_{i}", ["#9ED8E8", "#F5C26B", "#A8D5A2", "#C7B8EA"][i]), col=col)
        # hand-sanitiser station (on the wall the hero walks past)
        _box(sc, "sanitiser", (0.14, 0.1, 0.26), (2.8, WALL_Y - 0.06, 1.35), m_white, bevel=0.02, col=col, line=0.003)
        # benches + plants on the door wall
        for i, x in enumerate((5.5, 15.5)):
            _box(sc, f"bench_{i}", (1.4, 0.45, 0.06), (x, -WALL_Y + 0.3, 0.45), m_door, bevel=0.015, col=col, line=0.003)
            for dx in (-0.6, 0.6):
                _box(sc, f"bench_leg_{i}_{dx}", (0.05, 0.4, 0.45), (x + dx, -WALL_Y + 0.3, 0.22), m_steel, col=col)
        for i, x in enumerate((8.0, 20.0)):
            mesh_object(sc, f"pot_{i}", bm_transform(bm_cylinder(0.18, 0.4, 24, True, 0.14), (x, -WALL_Y + 0.3, 0.2)),
                        m_pot, col=col)
            pl = mesh_object(sc, f"plant_{i}", bm_transform(bm_sphere(0.32, 16, 10, (1, 1, 1.3)),
                                                            (x, -WALL_Y + 0.3, 0.75)), m_plant, col=col)
            toon.outline(pl, 0.006)

    if coated:
        out["coating"] = coating(sc, X0 + 0.2, X1 - 0.2, col=col)
    return out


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
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.55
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
    mul.inputs[1].default_value = 0.55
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
    m_duvet = toon.toon("B_duvet", "#8FB6E8", "#5876B5", rim=0.2, threshold=0.3)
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
    pil = mesh_object(sc, "pillow", bm_transform(bm_capsule(0.16, 0.55, 24, 12), (0, 0.95, 0.68),
                                                 (0, math.radians(90), 0), (0.55, 1, 1)), m_pillow, col=col)
    subsurf(pil, 1, 2)
    toon.outline(pil, 0.004)
    out["pillow"] = pil
    # duvet: grid with soft lumps where the body is; covers to the chest
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=40, y_segments=50, size=0.5)
    for v in bm.verts:
        x, y = v.co.x * 1.6, v.co.y * 1.75
        body = math.exp(-((x / 0.36) ** 2)) * 0.3
        legs = math.exp(-(((abs(x) - 0.12) / 0.11) ** 2)) * 0.04 if y < -0.2 else 0
        fold = 0.012 * math.sin(y * 9 + x * 3)
        drape = -0.25 * max(0.0, (abs(x) - 0.72) / 0.1) if abs(x) > 0.72 else 0.0
        v.co = Vector((x, y, 0.64 + body + legs + fold + drape))
    bmesh.ops.transform(bm, matrix=__import__("mathutils").Matrix.Translation((0, -0.24, 0)), verts=bm.verts)
    duvet = mesh_object(sc, "duvet", bm, m_duvet, col=col)
    sol = duvet.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.03
    subsurf(duvet, 1, 2)
    toon.outline(duvet, 0.005)
    out["duvet"] = duvet
    _box(sc, "duvet_fold", (1.45, 0.16, 0.07), (0, 0.6, 0.93), m_sheet, bevel=0.025, col=col, line=0.004)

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


def studio(sc, top="#FFFFFF", bottom="#D9F0FA"):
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
