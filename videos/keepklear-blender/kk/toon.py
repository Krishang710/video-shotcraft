"""Cel-shading materials and outlines (EEVEE).

Look recipe, used for every character, prop and set:
  * 2-tone light/shade split through Shader-to-RGB + constant colour ramp
  * crisp rim light band (Layer Weight -> constant ramp)
  * optional hard specular band for metal and plastic
  * inverted-hull outline (Solidify, flipped normals, back-face culled)
Materials are cached by name, so a colour defined once in config is the
exact same datablock in every shot.
"""
import os

import bpy

from . import config as C
from .util import lin

_cache = {}


def _nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return nt, nt.nodes, nt.links


def _sock(node, name, kind=None, out=False):
    socks = node.outputs if out else node.inputs
    for s in socks:
        if s.name == name and (kind is None or s.type == kind):
            return s
    raise KeyError(name)


def _mix_rgb(nodes, links, fac, a, b, blend="MIX"):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    if isinstance(fac, (int, float)):
        _sock(m, "Factor", "VALUE").default_value = fac
    else:
        links.new(fac, _sock(m, "Factor", "VALUE"))
    for name, v in (("A", a), ("B", b)):
        s = _sock(m, name, "RGBA")
        if isinstance(v, tuple):
            s.default_value = v
        else:
            links.new(v, s)
    return _sock(m, "Result", "RGBA", out=True)


def _ramp(nodes, links, src, stops, interp="CONSTANT"):
    """stops: list of (position, rgba)."""
    r = nodes.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    while len(els) > 1:
        els.remove(els[-1])
    els[0].position, els[0].color = stops[0]
    for pos, col in stops[1:]:
        e = els.new(pos)
        e.color = col
    links.new(src, r.inputs["Fac"])
    return r.outputs["Color"]


def toon(name, base, shade=None, rim=0.25, rim_color="#FFFFFF", spec=0.0, spec_size=0.35,
         threshold=0.42, alpha=1.0, emission=0.0, three_tone=False, pattern=None, pattern_scale=20.0,
         pattern_strength=0.18):
    """Main cel material. Colours are sRGB hex strings.

    pattern: None | 'rings' (fingerprint ridges) | 'streaks' (brushed metal)
             | 'dots' (cell texture). Drawn as hard-edged darker lines.
    """
    if name in _cache:
        return _cache[name]
    mat = bpy.data.materials.new(name)
    nt, N, L = _nodes(mat)
    base_c = lin(base)
    shade_c = lin(shade) if shade else tuple([c * 0.55 for c in base_c[:3]] + [1.0])

    diff = N.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = N.new("ShaderNodeShaderToRGB")
    L.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    bw = N.new("ShaderNodeRGBToBW")
    L.new(s2r.outputs["Color"], bw.inputs["Color"])
    if three_tone:
        mid = tuple([(a + b) / 2 for a, b in zip(base_c[:3], shade_c[:3])] + [1.0])
        col = _ramp(N, L, bw.outputs["Val"], [(0.0, shade_c), (threshold * 0.6, mid), (threshold, base_c)])
    else:
        col = _ramp(N, L, bw.outputs["Val"], [(0.0, shade_c), (threshold, base_c)])

    if spec > 0:
        gl = N.new("ShaderNodeBsdfAnisotropic") if False else N.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.25
        s2 = N.new("ShaderNodeShaderToRGB")
        L.new(gl.outputs[0], s2.inputs["Shader"])
        bw2 = N.new("ShaderNodeRGBToBW")
        L.new(s2.outputs["Color"], bw2.inputs["Color"])
        hi = _ramp(N, L, bw2.outputs["Val"], [(0.0, (0, 0, 0, 1)), (spec_size, (spec, spec, spec, 1))])
        col = _mix_rgb(N, L, 1.0, col, hi, "ADD")

    if rim > 0:
        lw = N.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.3
        rr = _ramp(N, L, lw.outputs["Facing"], [(0.0, (0, 0, 0, 1)), (0.72, (1, 1, 1, 1))])
        bw3 = N.new("ShaderNodeRGBToBW")
        L.new(rr, bw3.inputs["Color"])
        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = rim
        L.new(bw3.outputs["Val"], mul.inputs[0])
        col = _mix_rgb(N, L, mul.outputs["Value"], col, lin(rim_color), "SCREEN")

    if pattern:
        tc = N.new("ShaderNodeTexCoord")
        mp = N.new("ShaderNodeMapping")
        L.new(tc.outputs["Object"], mp.inputs["Vector"])
        if pattern == "rings":
            tx = N.new("ShaderNodeTexWave")
            tx.wave_type = "RINGS"
            tx.inputs["Scale"].default_value = pattern_scale
            tx.inputs["Distortion"].default_value = 4.0
            tx.inputs["Detail"].default_value = 2.0
            mask_src = tx.outputs["Fac"]
            stops = [(0.0, (0, 0, 0, 1)), (0.82, (1, 1, 1, 1))]
        elif pattern == "streaks":
            mp.inputs["Scale"].default_value = (0.02, 1.0, 1.0)
            tx = N.new("ShaderNodeTexNoise")
            tx.inputs["Scale"].default_value = pattern_scale
            tx.inputs["Detail"].default_value = 6.0
            mask_src = tx.outputs["Fac"]
            stops = [(0.0, (0, 0, 0, 1)), (0.62, (1, 1, 1, 1))]
        else:
            tx = N.new("ShaderNodeTexVoronoi")
            tx.inputs["Scale"].default_value = pattern_scale
            mask_src = tx.outputs["Distance"]
            stops = [(0.0, (1, 1, 1, 1)), (0.18, (0, 0, 0, 1))]
        L.new(mp.outputs["Vector"], tx.inputs["Vector"])
        mask = _ramp(N, L, mask_src, stops)
        bwm = N.new("ShaderNodeRGBToBW")
        L.new(mask, bwm.inputs["Color"])
        mm = N.new("ShaderNodeMath")
        mm.operation = "MULTIPLY"
        mm.inputs[1].default_value = pattern_strength
        L.new(bwm.outputs["Val"], mm.inputs[0])
        col = _mix_rgb(N, L, mm.outputs["Value"], col, shade_c, "MIX")

    if os.environ.get("KK_STYLE") == "mob":
        # painted look: soft brush-noise over the flat colour
        pn = N.new("ShaderNodeTexNoise")
        pn.inputs["Scale"].default_value = 9.0
        pn.inputs["Detail"].default_value = 8.0
        pn.inputs["Roughness"].default_value = 0.65
        pr = _ramp(N, L, pn.outputs["Fac"], [(0.0, (0.88, 0.88, 0.9, 1)), (1.0, (1.04, 1.04, 1.04, 1))], interp="LINEAR")
        col = _mix_rgb(N, L, 1.0, col, pr, "MULTIPLY")

    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0 + emission
    L.new(col, em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    shader = em.outputs["Emission"]
    if alpha < 1.0:
        tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        mx.inputs["Fac"].default_value = alpha
        L.new(tr.outputs[0], mx.inputs[1])
        L.new(shader, mx.inputs[2])
        shader = mx.outputs[0]
        mat.surface_render_method = "BLENDED"
    L.new(shader, out.inputs["Surface"])
    mat.diffuse_color = base_c
    _cache[name] = mat
    return mat


def flat(name, color, strength=1.0, alpha=1.0, blended=True):
    """Unlit colour: motion graphics, UI, glows, outlines."""
    if name in _cache:
        return _cache[name]
    mat = bpy.data.materials.new(name)
    nt, N, L = _nodes(mat)
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color)
    em.inputs["Strength"].default_value = strength
    out = N.new("ShaderNodeOutputMaterial")
    shader = em.outputs[0]
    if alpha < 1.0:
        tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        mx.inputs["Fac"].default_value = alpha
        L.new(tr.outputs[0], mx.inputs[1])
        L.new(shader, mx.inputs[2])
        shader = mx.outputs[0]
        if blended:
            mat.surface_render_method = "BLENDED"
    L.new(shader, out.inputs["Surface"])
    mat.diffuse_color = lin(color)
    _cache[name] = mat
    return mat


def animated_alpha_flat(name, color, strength=1.0):
    """Flat colour whose opacity is keyable via mat['alpha'] -> node value.

    Returns (material, value_node). Key value_node.outputs[0].default_value.
    """
    mat = bpy.data.materials.new(name)
    nt, N, L = _nodes(mat)
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color)
    em.inputs["Strength"].default_value = strength
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    val = N.new("ShaderNodeValue")
    val.outputs[0].default_value = 1.0
    L.new(val.outputs[0], mx.inputs["Fac"])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(em.outputs[0], mx.inputs[2])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(mx.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat, val


def outline_mat(color=None):
    name = "OUTLINE_" + (color or C.PALETTE["outline"]).lstrip("#")
    if name in _cache:
        return _cache[name]
    mat = flat(name, color or C.PALETTE["outline"])
    mat.use_backface_culling = True
    mat.use_backface_culling_shadow = True
    _cache[name] = mat
    return mat


def outline(ob, thickness=0.006, color=None):
    """Inverted-hull outline: constant-ish line weight, renders in EEVEE and Cycles."""
    data = ob.data
    if data is None or not hasattr(data, "materials"):
        return None
    if len(data.materials) == 0:
        data.materials.append(toon("DEFAULT_TOON", "#CCCCCC"))
    data.materials.append(outline_mat(color))
    m = ob.modifiers.new("Outline", "SOLIDIFY")
    m.thickness = thickness
    m.offset = 1.0
    m.use_flip_normals = True
    m.use_rim = False
    m.use_even_offset = True
    m.material_offset = len(data.materials) - 1
    return m


def image_material(name, img, strength=1.0):
    mat = bpy.data.materials.new(name)
    nt, N, L = _nodes(mat)
    tex = N.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Cubic"
    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    L.new(tex.outputs["Color"], em.inputs["Color"])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    val = N.new("ShaderNodeMath")
    val.operation = "MULTIPLY"
    val.inputs[1].default_value = 1.0
    val.label = "opacity"
    L.new(tex.outputs["Alpha"], val.inputs[0])
    L.new(val.outputs[0], mx.inputs["Fac"])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(em.outputs[0], mx.inputs[2])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(mx.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
    return mat


def opacity_socket(mat):
    """The keyable opacity input of image_material()."""
    for n in mat.node_tree.nodes:
        if n.label == "opacity":
            return n.inputs[1]
    return None


def gradient_world(sc, top, bottom, strength=1.0):
    """Two-colour vertical gradient background (camera-facing, studio look)."""
    w = sc.world
    nt = w.node_tree
    N, L = nt.nodes, nt.links
    bg = N.get("BG_CAM")
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Window"], sep.inputs[0])
    col = _ramp(N, L, sep.outputs["Y"], [(0.0, lin(bottom)), (1.0, lin(top))], interp="EASE")
    L.new(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return w


def toon_image(name, img, shade=0.72, rim=0.2, spec=0.0, threshold=0.35):
    """Cel shading over an image texture (product label)."""
    mat = bpy.data.materials.new(name)
    nt, N, L = _nodes(mat)
    tex = N.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Cubic"
    diff = N.new("ShaderNodeBsdfDiffuse")
    s2r = N.new("ShaderNodeShaderToRGB")
    L.new(diff.outputs[0], s2r.inputs["Shader"])
    bw = N.new("ShaderNodeRGBToBW")
    L.new(s2r.outputs["Color"], bw.inputs["Color"])
    lit = _ramp(N, L, bw.outputs["Val"], [(0.0, (shade, shade, shade, 1)), (threshold, (1, 1, 1, 1))])
    col = _mix_rgb(N, L, 1.0, tex.outputs["Color"], lit, "MULTIPLY")
    if spec > 0:
        gl = N.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.2
        s2 = N.new("ShaderNodeShaderToRGB")
        L.new(gl.outputs[0], s2.inputs["Shader"])
        bw2 = N.new("ShaderNodeRGBToBW")
        L.new(s2.outputs["Color"], bw2.inputs["Color"])
        hi = _ramp(N, L, bw2.outputs["Val"], [(0.0, (0, 0, 0, 1)), (0.5, (spec, spec, spec, 1))])
        col = _mix_rgb(N, L, 1.0, col, hi, "ADD")
    if rim > 0:
        lw = N.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.3
        rr = _ramp(N, L, lw.outputs["Facing"], [(0.0, (0, 0, 0, 1)), (0.72, (rim, rim, rim, 1))])
        col = _mix_rgb(N, L, 1.0, col, rr, "SCREEN")
    em = N.new("ShaderNodeEmission")
    L.new(col, em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(em.outputs[0], out.inputs["Surface"])
    return mat
