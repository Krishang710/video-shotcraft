"""Cel-shading materials and outlines (EEVEE).

Look recipe, used for every character, prop and set:
  * 2-tone light/shade split through Shader-to-RGB + constant colour ramp
  * crisp rim light band (Layer Weight -> constant ramp)
  * optional hard specular band for metal and plastic
  * inverted-hull outline (Solidify, flipped normals, back-face culled)
Materials are cached by name, so a colour defined once in config is the
exact same datablock in every shot.
"""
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


def mood(nodes, links, which):
    """Scene light colour ('kk_lit') or shadow colour ('kk_shade').

    Shader-to-RGB cel shading ignores lamp colour, so each scene carries its
    own two tints (set with util.set_mood) and every cel material reads them.
    """
    for n in nodes:
        if n.type == "ATTRIBUTE" and n.attribute_name == which:
            return n.outputs["Color"]
    a = nodes.new("ShaderNodeAttribute")
    a.attribute_type = "VIEW_LAYER"
    a.attribute_name = which
    return a.outputs["Color"]


def _step(nodes, links, src, edge, soft=0.03):
    m = nodes.new("ShaderNodeMapRange")
    m.interpolation_type = "SMOOTHSTEP"
    m.inputs["From Min"].default_value = edge - soft
    m.inputs["From Max"].default_value = edge + soft
    links.new(src, m.inputs["Value"])
    return m.outputs["Result"]


def cel(nodes, links, lit_col, shade_col, threshold, soft=0.03):
    """Two-tone cel split between lit_col and shade_col (sockets or colours)."""
    diff = nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = nodes.new("ShaderNodeShaderToRGB")
    links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    bw = nodes.new("ShaderNodeRGBToBW")
    links.new(s2r.outputs["Color"], bw.inputs["Color"])
    fac = _step(nodes, links, bw.outputs["Val"], threshold, soft)
    a = _mix_rgb(nodes, links, 1.0, shade_col, mood(nodes, links, "kk_shade"), "MULTIPLY")
    b = _mix_rgb(nodes, links, 1.0, lit_col, mood(nodes, links, "kk_lit"), "MULTIPLY")
    return _mix_rgb(nodes, links, fac, a, b), fac


def _paint(N, L, grad, wash, tiles):
    """Multiplier colour for painted backgrounds (world-space, no UVs needed)."""
    geo = N.new("ShaderNodeNewGeometry")
    out = None

    def mul(c):
        return c if out is None else _mix_rgb(N, L, 1.0, out, c, "MULTIPLY")

    if grad:
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(geo.outputs["Position"], sep.inputs[0])
        m = N.new("ShaderNodeMapRange")
        m.interpolation_type = "SMOOTHSTEP"
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = grad[0], grad[1]
        L.new(sep.outputs["Z"], m.inputs["Value"])
        out = mul(_mix_rgb(N, L, m.outputs["Result"], lin(grad[2]), (1, 1, 1, 1)))
    if wash:
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 0.9
        n.inputs["Detail"].default_value = 5.0
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        lo, hi = 1 - wash, 1 + wash * 0.4
        out = mul(_ramp(N, L, n.outputs["Fac"], [(0.35, (lo, lo, lo * 1.02, 1)), (0.65, (hi, hi, hi, 1))], "EASE"))
    if tiles:
        b = N.new("ShaderNodeTexBrick")
        b.offset = 0.0
        b.inputs["Scale"].default_value = 1.0
        b.inputs["Brick Width"].default_value = tiles
        b.inputs["Row Height"].default_value = tiles
        b.inputs["Mortar Size"].default_value = 0.005
        b.inputs["Mortar Smooth"].default_value = 0.2
        b.inputs["Color1"].default_value = (1, 1, 1, 1)
        b.inputs["Color2"].default_value = (0.90, 0.93, 0.95, 1)
        b.inputs["Mortar"].default_value = (0.62, 0.68, 0.74, 1)
        L.new(geo.outputs["Position"], b.inputs["Vector"])
        out = mul(b.outputs["Color"])
    return out


def toon(name, base, shade=None, rim=0.25, rim_color="#FFFFFF", spec=0.0, spec_size=0.35,
         threshold=0.42, alpha=1.0, emission=0.0, pattern=None, pattern_scale=20.0,
         pattern_strength=0.18, grad=None, wash=0.0, tiles=None, gloss=0.0):
    """Main cel material. Colours are sRGB hex strings.

    pattern: None | 'rings' (fingerprint ridges) | 'streaks' (brushed metal)
             | 'dots' (cell texture). Drawn as hard-edged darker lines.
    grad:    (z_low, z_high, hex) tints the colour towards hex at z_low, like a
             painted background; wash adds faint watercolour variation.
    tiles:   tile size in metres (thin joints + slight tone changes).
    gloss:   0..1 mirror-like reflection of the scene (polished floors).
    """
    if name in _cache:
        return _cache[name]
    mat = bpy.data.materials.new(name)
    nt, N, L = _nodes(mat)
    base_c = lin(base)
    shade_c = lin(shade) if shade else tuple([c * 0.55 for c in base_c[:3]] + [1.0])

    lit_in, dark_in = base_c, shade_c
    if grad or wash or tiles:
        paint = _paint(N, L, grad, wash, tiles)
        lit_in = _mix_rgb(N, L, 1.0, base_c, paint, "MULTIPLY")
        dark_in = _mix_rgb(N, L, 1.0, shade_c, paint, "MULTIPLY")
    col, _fac = cel(N, L, lit_in, dark_in, threshold)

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

    em = N.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0 + emission
    L.new(col, em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    shader = em.outputs["Emission"]
    if gloss > 0:
        gb = N.new("ShaderNodeBsdfGlossy")
        gb.inputs["Roughness"].default_value = 0.16
        gf = N.new("ShaderNodeLayerWeight")
        gf.inputs["Blend"].default_value = 0.45
        gm = N.new("ShaderNodeMapRange")
        gm.inputs["To Min"].default_value, gm.inputs["To Max"].default_value = gloss * 0.35, gloss
        L.new(gf.outputs["Facing"], gm.inputs["Value"])
        mg = N.new("ShaderNodeMixShader")
        L.new(gm.outputs["Result"], mg.inputs["Fac"])
        L.new(shader, mg.inputs[1])
        L.new(gb.outputs[0], mg.inputs[2])
        shader = mg.outputs[0]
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


def light_shape(name, color, strength=0.5, soft=(0.0, 1.0)):
    """Additive painted light (sun patches, beams, halos). The mesh's UV.y runs
    from 0 (opaque) to 1 (gone). Node 'LEVEL' is the keyable brightness."""
    mat = bpy.data.materials.new(name)
    nt, N, L = _nodes(mat)
    uv = N.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(uv.outputs[0], sep.inputs[0])
    m = N.new("ShaderNodeMapRange")
    m.interpolation_type = "SMOOTHSTEP"
    m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = soft
    m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = 1.0, 0.0
    L.new(sep.outputs["Y"], m.inputs["Value"])
    lv = N.new("ShaderNodeValue")
    lv.name = "LEVEL"
    lv.outputs[0].default_value = strength
    mu = N.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    L.new(m.outputs["Result"], mu.inputs[0])
    L.new(lv.outputs[0], mu.inputs[1])
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(color)
    L.new(mu.outputs[0], em.inputs["Strength"])
    tr = N.new("ShaderNodeBsdfTransparent")
    ad = N.new("ShaderNodeAddShader")
    L.new(tr.outputs[0], ad.inputs[0])
    L.new(em.outputs[0], ad.inputs[1])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(ad.outputs[0], out.inputs["Surface"])
    mat.surface_render_method = "BLENDED"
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
    dark = _mix_rgb(N, L, 1.0, tex.outputs["Color"], (shade, shade, shade * 1.06, 1), "MULTIPLY")
    col, _fac = cel(N, L, tex.outputs["Color"], dark, threshold)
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
