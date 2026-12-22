"""Look switch. KK_STYLE=clean (storyboard v1) or KK_STYLE=mob (v2).

'mob' is a hand-drawn TV-anime look inspired by the energy of Mob Psycho 100
(original designs, no characters or artwork from the show):
  * thick ink lines that 'boil' (line weight jitters on twos)
  * everything animated on twos (held for 2 frames), no motion blur
  * painted texture over flat colour
  * psychedelic swirl / speed-line backgrounds on emotional beats
"""
import math
import os

import bpy

from . import toon
from .util import lin, link, key, bm_plane, mesh_object, _fcurves

STYLE = os.environ.get("KK_STYLE", "clean")
MOB = STYLE == "mob"


def _all_ids(sc):
    seen = set()
    for ob in sc.objects:
        for idd in (ob, ob.data):
            if idd is not None and idd not in seen:
                seen.add(idd)
                yield idd
        for slot in getattr(ob, "material_slots", []):
            m = slot.material
            if m is not None and m.node_tree is not None and m.node_tree not in seen:
                seen.add(m.node_tree)
                yield m.node_tree
    if sc.world and sc.world.node_tree:
        yield sc.world.node_tree


def finish(sc, line_scale=1.9, boil=0.3):
    """Post-process a built shot scene into the active style."""
    if not MOB:
        return sc
    sc.render.use_motion_blur = False
    if sc.camera and sc.camera.data.dof.use_dof:   # flatter, cel-like depth
        sc.camera.data.dof.aperture_fstop *= 4
    # thicker, boiling ink lines
    for i, ob in enumerate(sc.objects):
        m = ob.modifiers.get("Outline") if hasattr(ob, "modifiers") else None
        if m is None:
            continue
        m.thickness *= line_scale
        base = m.thickness
        key(m, "thickness", 1, base)
        for fc in _fcurves(ob):
            if fc.data_path.endswith('"Outline"].thickness'):
                n = fc.modifiers.new("NOISE")
                n.scale = 1.0
                n.strength = base * boil * 2
                n.phase = i * 3.7
    # animate on twos: hold every pose for 2 frames
    for idd in _all_ids(sc):
        for fc in _fcurves(idd):
            if any(md.type == "STEPPED" for md in fc.modifiers):
                continue
            st = fc.modifiers.new("STEPPED")
            st.frame_step = 2
            st.frame_offset = 1
    return sc


def psy_background(sc, cam, name, colors, f_in, f_out, kind="swirl", dist=40.0, spin=1.0, bands=6.0,
                   size=None):
    """Camera-locked full-frame background: 'swirl' (psychedelic rings) or
    'speed' (radial speed lines). Colours: list of sRGB hex, used as hard bands."""
    size = size or dist * 2.2
    ob = mesh_object(sc, name, bm_plane(size * 16 / 9, size), _psy_mat(name, colors, kind, bands), smooth=False)
    ob.parent = cam
    ob.location = (0, 0, -dist)
    # appear/disappear on hard cuts, like an anime background swap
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
    else:
        gr = N.new("ShaderNodeTexGradient")
        gr.gradient_type = "RADIAL"
        L.new(tc.outputs["Object"], gr.inputs["Vector"])
        mul = N.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = bands * 10
        L.new(gr.outputs["Fac"], mul.inputs[0])
        fr = N.new("ShaderNodeMath")
        fr.operation = "FRACT"
        L.new(mul.outputs[0], fr.inputs[0])
        src = fr.outputs[0]
    r = N.new("ShaderNodeValToRGB")
    r.color_ramp.interpolation = "CONSTANT"
    els = r.color_ramp.elements
    els[0].color = lin(colors[0])
    els[1].position = 1.0 / len(colors)
    els[1].color = lin(colors[1 % len(colors)])
    for i, c in enumerate(colors[2:], start=2):
        e = els.new(i / len(colors))
        e.color = lin(c)
    L.new(src, r.inputs["Fac"])
    em = N.new("ShaderNodeEmission")
    L.new(r.outputs["Color"], em.inputs["Color"])
    out = N.new("ShaderNodeOutputMaterial")
    L.new(em.outputs[0], out.inputs["Surface"])
    return mat
