"""Finishing touches shared by every shot: the anime 'photography' pass
(glow, colour grade, soft vignette) and the graphic backgrounds."""
import bpy

from .util import lin, key, bm_plane, mesh_object

# per-shot grade: glow strength, saturation, gain (highlights), lift colour (shadows), vignette
GRADES = {
    "S01_Hospital":      (0.24, 1.06, "#FFFBF2", "#0A1230", 0.16),
    "S02_Contamination": (0.30, 1.10, "#F6FFF0", "#140A2C", 0.30),
    "S03_SickInBed":     (0.45, 1.05, "#F2F4FF", "#0A0E34", 0.34),
    "S04_Reveal":        (0.25, 1.06, "#FFFFFF", "#000000", 0.0),
    "S05_Application":   (0.24, 1.06, "#FFFBF2", "#0A1230", 0.14),
    "S06_Sneeze":        (0.24, 1.06, "#FFFBF2", "#0A1230", 0.16),
    "S07_Science2D":     (0.12, 1.05, "#FFFFFF", "#000000", 0.0),
    "S08_Finale":        (0.22, 1.06, "#FFFFFF", "#000000", 0.0),
}


def finish(sc):
    """Add the compositor finish to a built shot scene."""
    glow, sat, gain, lift, vig = GRADES.get(sc.name, (0.4, 1.05, "#FFFFFF", "#000000", 0.15))
    ng = bpy.data.node_groups.new(sc.name + "_FINISH", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    N, L = ng.nodes, ng.links
    rl = N.new("CompositorNodeRLayers")
    rl.scene = sc
    img = rl.outputs["Image"]

    g = N.new("CompositorNodeGlare")
    g.inputs["Type"].default_value = "Bloom"
    g.inputs["Threshold"].default_value = 0.97
    g.inputs["Smoothness"].default_value = 0.25
    g.inputs["Strength"].default_value = glow
    g.inputs["Size"].default_value = 0.62
    L.new(img, g.inputs["Image"])
    img = g.outputs["Image"]

    hs = N.new("CompositorNodeHueSat")
    hs.inputs["Saturation"].default_value = sat
    L.new(img, hs.inputs["Image"])
    img = hs.outputs["Image"]

    def mix(a, b, fac, blend):
        m = N.new("ShaderNodeMix")
        m.data_type, m.blend_type = "RGBA", blend
        socks = {s.name + s.type: s for s in m.inputs}
        socks["FactorVALUE"].default_value = fac
        for nm, v in (("ARGBA", a), ("BRGBA", b)):
            if isinstance(v, tuple):
                socks[nm].default_value = v
            else:
                L.new(v, socks[nm])
        return [o for o in m.outputs if o.type == "RGBA"][0]

    img = mix(img, lin(gain), 1.0, "MULTIPLY")
    img = mix(img, lin(lift), 0.55, "SCREEN")
    if vig:
        em = N.new("CompositorNodeEllipseMask")
        em.inputs["Size"].default_value = (0.92, 0.88)
        bl = N.new("CompositorNodeBlur")
        px = sc.render.resolution_y * sc.render.resolution_percentage / 100
        bl.inputs["Size"].default_value = (px * 0.42, px * 0.42)
        L.new(em.outputs["Mask"], bl.inputs["Image"])
        dark = mix((0.35, 0.36, 0.55, 1.0), (1.0, 1.0, 1.0, 1.0), 1.0, "MIX")
        fac = [s for s in dark.node.inputs if s.name == "Factor" and s.type == "VALUE"][0]
        L.new(bl.outputs["Image"], fac)
        img = mix(img, dark, vig, "MULTIPLY")
    out = N.new("NodeGroupOutput")
    L.new(img, out.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
    return sc


def psy_background(sc, cam, name, colors, f_in, f_out, kind="swirl", dist=40.0, spin=1.0, bands=6.0):
    """Camera-locked graphic background: 'swirl' (warped rings) or 'speed'
    (radial speed lines). Colours are used as hard bands."""
    size = dist * 2.4
    ob = mesh_object(sc, name, bm_plane(size * 16 / 9, size), _psy_mat(name, colors, kind, bands), smooth=False)
    ob.parent = cam
    ob.location = (0, 0, -dist)
    for attr in ("hide_render", "hide_viewport"):
        key(ob, attr, 0, True, "CONSTANT")
        key(ob, attr, f_in, False, "CONSTANT")
        key(ob, attr, f_out, True, "CONSTANT")
    key(ob, "rotation_euler", f_in, (0, 0, 0), "LINEAR")
    key(ob, "rotation_euler", f_out, (0, 0, spin * (f_out - f_in) / 30.0), "LINEAR")
    return ob


def _psy_mat(name, colors, kind, bands):
    mat = bpy.data.materials.new(name + "_MAT")
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    tc = N.new("ShaderNodeTexCoord")
    if kind == "swirl":
        tx = N.new("ShaderNodeTexWave")
        tx.wave_type = "RINGS"
        tx.rings_direction = "SPHERICAL"
        tx.inputs["Scale"].default_value = bands * 0.08
        tx.inputs["Distortion"].default_value = 9.0
        tx.inputs["Detail"].default_value = 1.5
        tx.inputs["Detail Scale"].default_value = 0.6
        L.new(tc.outputs["Object"], tx.inputs["Vector"])
        src = tx.outputs["Fac"]
    else:       # irregular wedges: noise sampled on the angle only
        gr = N.new("ShaderNodeTexGradient")
        gr.gradient_type = "RADIAL"
        L.new(tc.outputs["Object"], gr.inputs["Vector"])
        tx = N.new("ShaderNodeTexNoise")
        tx.noise_dimensions = "1D"
        tx.inputs["Scale"].default_value = bands * 14
        tx.inputs["Detail"].default_value = 2.0
        L.new(gr.outputs["Fac"], tx.inputs["W"])
        src = tx.outputs["Fac"]
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = "CONSTANT" if kind == "swirl" else "EASE"
    els = r.color_ramp.elements
    n = len(colors)
    pos = [i / n for i in range(n)] if kind == "swirl" else [0.38 + 0.26 * i / max(1, n - 1) for i in range(n)]
    els[0].position, els[0].color = pos[0], lin(colors[0])
    els[1].position, els[1].color = pos[1], lin(colors[1])
    for p, c in zip(pos[2:], colors[2:]):
        els.new(p).color = lin(c)
    L.new(src, r.inputs["Fac"])
    em = N.new("ShaderNodeEmission")
    L.new(r.outputs["Color"], em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(em.outputs[0], out.inputs["Surface"])
    return mat
