"""Scene, animation, camera and light helpers shared by every shot.

Written for Blender 5.x (tested on 5.3). Works without bpy.ops wherever
possible so the scripts run headless (`blender -b -P build.py`).
"""
import math

import bpy
import bmesh
from mathutils import Vector, Matrix

from . import config as C


# ------------------------------------------------------------------ colour
def lin(hex_or_rgb, alpha=1.0):
    """sRGB hex ('#RRGGBB') -> linear RGBA tuple used by shader sockets."""
    if isinstance(hex_or_rgb, str):
        h = hex_or_rgb.lstrip("#")
        rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    else:
        rgb = list(hex_or_rgb)[:3]

    def to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (*[to_lin(c) for c in rgb], alpha)


def pal(key, alpha=1.0):
    return lin(C.PALETTE[key], alpha)


# ------------------------------------------------------------------ scenes
def eevee_id():
    items = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    ids = [e.identifier for e in items]
    return "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in ids else "BLENDER_EEVEE"


def new_scene(name, length, world_color="#FFFFFF", world_strength=1.0):
    """Create a shot scene with the project's locked render settings."""
    if name in bpy.data.scenes:
        old = bpy.data.scenes[name]
        for ob in list(old.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.scenes.remove(old)
    sc = bpy.data.scenes.new(name)
    r = sc.render
    r.engine = eevee_id()
    r.resolution_x, r.resolution_y = C.RES_X, C.RES_Y
    r.resolution_percentage = C.RES_PERCENT
    r.fps, r.fps_base = C.FPS, 1.0
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    r.use_motion_blur = True
    r.motion_blur_shutter = 0.5
    r.film_transparent = False
    sc.frame_start, sc.frame_end = 1, length
    sc.frame_current = 1

    ee = sc.eevee
    ee.taa_render_samples = C.EEVEE_SAMPLES
    ee.taa_samples = 16
    for attr, val in (("use_shadows", True), ("use_raytracing", False),
                      ("shadow_ray_count", 1), ("shadow_step_count", 4)):
        if hasattr(ee, attr):
            setattr(ee, attr, val)

    # 'Standard' keeps flat cel colours exactly as picked (AgX/Filmic grey them out).
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0

    # World: the camera sees `world_color`; objects receive only a dim ambient
    # fill so the cel ramp is driven by the scene's own key/fill lights.
    w = bpy.data.worlds.new(name + "_World")
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    cam_bg = nt.nodes.new("ShaderNodeBackground")
    cam_bg.name = "BG_CAM"
    cam_bg.inputs["Color"].default_value = lin(world_color)
    cam_bg.inputs["Strength"].default_value = world_strength
    amb = nt.nodes.new("ShaderNodeBackground")
    amb.name = "BG_AMB"
    amb.inputs["Color"].default_value = lin("#DDE6F0")
    amb.inputs["Strength"].default_value = 0.12
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(amb.outputs[0], mix.inputs[1])
    nt.links.new(cam_bg.outputs[0], mix.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    sc.world = w
    set_mood(sc)

    # Outlines also get a Freestyle pass option, off by default (inverted hull is used).
    r.use_freestyle = False
    return sc


def set_mood(sc, lit="#FFFFFF", shade="#FFFFFF", frame=None, interp="BEZIER"):
    """Tint every cel material in the scene (lit side / shadow side)."""
    for prop, col in (("kk_lit", lit), ("kk_shade", shade)):
        sc[prop] = list(lin(col))
        if frame is not None:
            sc.keyframe_insert(data_path=f'["{prop}"]', frame=frame)


def link(sc, ob, collection=None):
    (collection or sc.collection).objects.link(ob)
    return ob


def collection(sc, name):
    col = bpy.data.collections.new(name)
    sc.collection.children.link(col)
    return col


def empty(sc, name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, size=0.2, kind="PLAIN_AXES", col=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = kind
    ob.empty_display_size = size
    ob.location = loc
    ob.rotation_euler = rot
    if parent:
        ob.parent = parent
    link(sc, ob, col)
    return ob


def mesh_object(sc, name, bm, material=None, parent=None, smooth=True, col=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if material is not None:
        mats = material if isinstance(material, (list, tuple)) else [material]
        for m in mats:
            me.materials.append(m)
    if parent:
        ob.parent = parent
    link(sc, ob, col)
    return ob


def set_parent_keep(ob, parent, bone=None):
    """Parent while keeping the current world transform (no bpy.ops)."""
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent = parent
    if bone:
        ob.parent_type = "BONE"
        ob.parent_bone = bone
    bpy.context.view_layer.update()
    ob.matrix_world = mw


# ------------------------------------------------------------------ keyframes
_INTERP = {"LINEAR", "CONSTANT", "BEZIER", "SINE", "QUAD", "CUBIC", "QUART",
           "QUINT", "EXPO", "CIRC", "BACK", "BOUNCE", "ELASTIC"}


def _fcurves(id_data):
    ad = id_data.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    try:  # Blender 4.4+ layered actions
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        if cb is not None:
            return cb.fcurves
    except Exception:
        pass
    return getattr(act, "fcurves", [])


def key(target, path, frame, value=None, interp="BEZIER", easing="AUTO", index=-1):
    """Set (optionally) and keyframe a property, then set that key's interpolation.

    interp: BEZIER (ease in/out), LINEAR, CONSTANT or a Penner easing such as
    EXPO, BACK, SINE, QUART with easing EASE_IN / EASE_OUT / EASE_IN_OUT.
    """
    if value is not None:
        if index >= 0:
            getattr(target, path)[index] = value
        else:
            setattr(target, path, value)
    target.keyframe_insert(data_path=path, frame=frame, index=index)
    id_data = target.id_data
    full = path
    if target != id_data and hasattr(target, "path_from_id"):
        full = target.path_from_id(path)
    for fc in _fcurves(id_data):
        if fc.data_path != full or (index >= 0 and fc.array_index != index):
            continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.01:
                kp.interpolation = interp
                if interp not in ("BEZIER", "LINEAR", "CONSTANT"):
                    kp.easing = easing
    return target


def keys(target, path, pairs, interp="BEZIER", easing="AUTO", index=-1):
    for f, v in pairs:
        key(target, path, f, v, interp, easing, index)


def show(ob, frame_on, frame_off=None):
    """Visible from frame_on (inclusive) until frame_off (exclusive)."""
    for attr in ("hide_render", "hide_viewport"):
        key(ob, attr, 0, True, "CONSTANT")
        key(ob, attr, frame_on, False, "CONSTANT")
        if frame_off is not None:
            key(ob, attr, frame_off, True, "CONSTANT")


def hide_tree(ob, frame_on, frame_off=None):
    show(ob, frame_on, frame_off)
    for ch in ob.children:
        hide_tree(ch, frame_on, frame_off)


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out_back(t, s=1.70158):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


# ------------------------------------------------------------------ camera
def camera(sc, name="CAM", lens=35, loc=(0, -6, 1.6), target=(0, 0, 1.2), dof_fstop=None,
           sensor=36.0, clip_start=0.01, clip_end=200):
    """Camera aimed with a Track-To at an empty, so a move = keying two points.

    Returns (camera_object, aim_empty). Focus distance follows the aim empty.
    """
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.sensor_width = sensor
    cam_data.clip_start, cam_data.clip_end = clip_start, clip_end
    cam = bpy.data.objects.new(name, cam_data)
    cam.location = loc
    link(sc, cam)
    aim = empty(sc, name + "_AIM", target, size=0.15, kind="SPHERE")
    tr = cam.constraints.new("TRACK_TO")
    tr.target = aim
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    if dof_fstop:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = aim
        cam_data.dof.aperture_fstop = dof_fstop
    sc.camera = cam
    return cam, aim


def handheld(ob, start, end, amp=0.01, freq=0.35, seed=1, path="location"):
    """Add subtle noise to an object's channels (camera life)."""
    if not ob.animation_data or not ob.animation_data.action:
        key(ob, path, start)
    for fc in _fcurves(ob):
        if fc.data_path == path:
            m = fc.modifiers.new("NOISE")
            m.scale = 1.0 / max(freq, 1e-3) * 10
            m.strength = amp * 2
            m.phase = seed * 13.7 + fc.array_index * 5.1
            m.use_restricted_range = True
            m.frame_start, m.frame_end = start, end
            m.blend_in = m.blend_out = 6


# ------------------------------------------------------------------ lights
def area_light(sc, name, loc, target=None, power=300, size=1.0, color="#FFFFFF", size_y=None,
               shape="RECTANGLE", shadow=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power
    ld.color = lin(color)[:3]
    ld.shape = shape
    ld.size = size
    ld.size_y = size_y or size
    if hasattr(ld, "use_shadow"):
        ld.use_shadow = shadow
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    link(sc, ob)
    if target is not None:
        aim_at(ob, target)
    return ob


def sun(sc, name, rot_deg=(50, 0, 30), strength=3.0, color="#FFFFFF", angle_deg=2.0):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = strength
    ld.color = lin(color)[:3]
    ld.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, ld)
    ob.rotation_euler = [math.radians(a) for a in rot_deg]
    link(sc, ob)
    return ob


def point_light(sc, name, loc, power=100, color="#FFFFFF", radius=0.1):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = power
    ld.color = lin(color)[:3]
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    link(sc, ob)
    return ob


def aim_at(ob, target):
    d = Vector(target) - Vector(ob.location)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


# ------------------------------------------------------------------ primitives (bmesh)
def bm_capsule(radius, length, segments=24, rings=12):
    """Capsule along Z, centred at origin. length = straight middle part."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    for v in bm.verts:
        if v.co.z > 1e-5:
            v.co.z += length / 2
        elif v.co.z < -1e-5:
            v.co.z -= length / 2
    return bm


def bm_sphere(radius, segments=32, rings=16, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    return bm


def bm_box(sx, sy, sz, bevel=0.0, segments=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segments, profile=0.5,
                        affect="EDGES")
    return bm


def bm_cylinder(radius, depth, segments=32, cap=True, radius2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius if radius2 is None else radius2,
                          depth=depth)
    return bm


def bm_cone(r1, r2, depth, segments=16):
    return bm_cylinder(r1, depth, segments, True, r2)


def bm_torus(major, minor, seg_major=48, seg_minor=12, arc=2 * math.pi):
    bm = bmesh.new()
    verts = []
    full = abs(arc - 2 * math.pi) < 1e-6
    n_maj = seg_major if full else seg_major + 1
    for i in range(n_maj):
        a = arc * i / seg_major
        ring = []
        for j in range(seg_minor):
            b = 2 * math.pi * j / seg_minor
            x = (major + minor * math.cos(b)) * math.cos(a)
            y = (major + minor * math.cos(b)) * math.sin(a)
            z = minor * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    rng = seg_major if full else seg_major
    for i in range(rng):
        r0, r1 = verts[i], verts[(i + 1) % n_maj]
        for j in range(seg_minor):
            bm.faces.new((r0[j], r1[j], r1[(j + 1) % seg_minor], r0[(j + 1) % seg_minor]))
    return bm


def bm_lathe(profile, segments=48):
    """Revolve a list of (radius, z) points around Z (bottom to top)."""
    bm = bmesh.new()
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        a, b = rings[k], rings[k + 1]
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((a[i], a[j], b[j], b[i]))
    # caps
    if profile[0][0] > 1e-4:
        bm.faces.new(list(reversed(rings[0])))
    if profile[-1][0] > 1e-4:
        bm.faces.new(rings[-1])
    bm.normal_update()
    return bm


def bm_plane(sx, sy):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts)
    return bm


def bm_transform(bm, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    from mathutils import Euler
    m = Matrix.Translation(loc) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*scale, 1))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def subsurf(ob, levels=1, render=2):
    m = ob.modifiers.new("Subdivision", "SUBSURF")
    m.levels, m.render_levels = levels, render
    return m


# ------------------------------------------------------------------ text & images
_fonts = {}


def font(path):
    if path not in _fonts:
        try:
            _fonts[path] = bpy.data.fonts.load(path, check_existing=True)
        except Exception:
            _fonts[path] = None
    return _fonts[path]


def text(sc, name, body, size=0.5, loc=(0, 0, 0), rot=(math.radians(90), 0, 0), material=None,
         bold=True, align="CENTER", extrude=0.0, bevel=0.0, spacing=1.0, parent=None, col=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    f = font(C.FONT_BOLD if bold else C.FONT_LIGHT)
    if f:
        cu.font = f
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.space_character = spacing
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc
    ob.rotation_euler = rot
    if material:
        cu.materials.append(material)
    if parent:
        ob.parent = parent
    link(sc, ob, col)
    return ob


def load_image(path):
    return bpy.data.images.load(path, check_existing=True)


def image_plane(sc, name, path, height=1.0, loc=(0, 0, 0), rot=(math.radians(90), 0, 0),
                emission=1.0, parent=None, col=None):
    """Unlit plane showing a PNG with alpha (logos, labels)."""
    img = load_image(path)
    w, h = img.size
    aspect = w / h if h else 1
    bm = bm_plane(height * aspect, height)
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uv].uv = (co.x / (height * aspect) + 0.5, co.y / height + 0.5)
    from . import toon
    mat = toon.image_material(name + "_MAT", img, emission)
    ob = mesh_object(sc, name, bm, mat, parent, smooth=False, col=col)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def bm_limb(p0, p1, r0, r1, segments=16, rings=8):
    """Tapered capsule from point p0 (radius r0) to p1 (radius r1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    ln = d.length
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=1.0)
    for v in bm.verts:
        z = v.co.z
        r = r1 if z > 0 else r0
        v.co.x *= r
        v.co.y *= r
        v.co.z = z * r + (ln if z > 1e-5 else 0.0)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    m = q.to_matrix().to_4x4()
    m.translation = p0
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def world_matrix(sc, ob, frame):
    """Evaluated world matrix of `ob` at `frame` in scene `sc`.

    Works for any scene (not just the active one) and in background mode,
    where Object.matrix_world of a non-active scene is never updated.
    """
    sc.frame_set(frame)
    dg = sc.view_layers[0].depsgraph
    dg.update()
    return ob.evaluated_get(dg).matrix_world.copy()
