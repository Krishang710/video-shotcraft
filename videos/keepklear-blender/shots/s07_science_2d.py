"""Shot 7 (23.0-27.0 s, 120 f): clean 2D scientific motion graphics.
Cross-section of the treated rail: steel, the Keep Klear coat and its
nano-structure. A sneeze droplet carrying bacteria lands; the bacteria
settle on the coat, it activates, and they break apart.

Built as flat unlit shapes in Blender under an orthographic camera, so it
stays in the same file/pipeline and cuts seamlessly with the 3D shots.

  f1-12   continues shot 6's push (ortho zoom 7 -> 4)
  f8-30   droplet falls, splats; bacteria settle on the nano-spikes
  f34-46  coat activates (spikes light up, rings)
  f46-76  bacteria shake, flash, burst into fragments
  f72-98  caption
  f98-120 IRIS: white disc opens from the centre and fills the frame
          -> shot 8 opens on the white bottle label and pulls back
"""
import math
import random

import bmesh
from mathutils import Vector

from kk import config as C, util as U, toon, props

NAME, LENGTH = "S07_Science2D", 120
STILLS = [6, 26, 44, 60, 90, 112]


def disc(sc, name, r, color, y=0.0, alpha=1.0, seg=64, parent=None, strength=1.0):
    m = toon.flat(f"2D_{color.lstrip('#')}_{int(alpha * 100)}_{int(strength * 10)}", color, strength, alpha)
    ob = U.mesh_object(sc, name, U.bm_transform(U.bm_cylinder(r, 0.001, seg), (0, 0, 0), (math.radians(90), 0, 0)), m,
                       parent=parent, smooth=False)
    ob.location.y = y
    return ob


def rect(sc, name, w, h, color, loc, alpha=1.0, round_=0.0, parent=None):
    m = toon.flat(f"2D_{color.lstrip('#')}_{int(alpha * 100)}_10", color, 1.0, alpha)
    bm = U.bm_box(w, 0.001, h, bevel=round_, segments=6) if round_ else U.bm_box(w, 0.001, h)
    ob = U.mesh_object(sc, name, bm, m, parent=parent, smooth=False)
    ob.location = loc
    return ob


def germ2d(sc, name, loc, rot, mat):
    """Flat bacterium: dark outline capsule + fill + two eyes."""
    root = U.empty(sc, name, loc, (0, rot, 0), size=0.05)
    def capsule(w, h, m, y):
        bm = U.bm_capsule(h / 2, w - h, 24, 12)
        U.bm_transform(bm, (0, 0, 0), (0, math.radians(90), 0), (1, 0.001 / h, 1))
        o = U.mesh_object(sc, name + "_c", bm, m, parent=root, smooth=False)
        o.location.y = y
        return o
    capsule(0.30, 0.15, toon.flat("2D_outline", C.PALETTE["germ_dark"]), 0.002)
    capsule(0.27, 0.12, mat, 0.0)
    for sx in (-1, 1):
        e = disc(sc, name + "_eye", 0.017, "#FFFFFF", -0.002, parent=root)
        e.location.x, e.location.z = 0.045 * sx, 0.012
        p = disc(sc, name + "_pupil", 0.008, C.PALETTE["germ_dark"], -0.003, parent=root)
        p.location.x, p.location.z = 0.045 * sx - 0.004, 0.008
    return root


def build():
    sc = U.new_scene(NAME, LENGTH, "#F3FAFD")
    rnd = random.Random(77)
    P = C.PALETTE
    toon.gradient_world(sc, "#FFFFFF", "#E3F3FB")

    # orthographic camera looking +Y at the X/Z plane
    cam, aim = U.camera(sc, "CAM_S07", lens=50, loc=(0, -10, -0.15), target=(0, 0, -0.15))
    cam.data.type = "ORTHO"
    U.key(cam.data, "ortho_scale", 1, 7.0, "EXPO", "EASE_OUT")
    U.key(cam.data, "ortho_scale", 14, 3.6, "LINEAR")
    U.key(cam.data, "ortho_scale", 96, 3.3)

    # ---- cross-section: steel, coat, nano-spikes
    rect(sc, "steel", 9, 2.4, P["steel"], (0, 0.05, -1.8))     # reaches past the frame in the widest view
    for i in range(14):
        rect(sc, f"steel_line_{i}", 9, 0.008, "#9AA6AE", (0, 0.04, -0.75 - i * 0.12))
    coat = rect(sc, "coat", 9, 0.14, P["kk_sky"], (0, 0.03, -0.53), alpha=0.85)
    spike_mat, spike_glow = props.keyable_emission("2D_spike", P["kk_blue"], 1.0)
    spikes = []
    for i in range(60):
        x = -4.5 + i * 0.15
        bm = bmesh.new()
        a = bm.verts.new((x - 0.035, 0, -0.46))
        b = bm.verts.new((x + 0.035, 0, -0.46))
        c = bm.verts.new((x, 0, -0.33 - 0.02 * math.sin(i * 1.7)))
        bm.faces.new((a, b, c))
        spikes.append(U.mesh_object(sc, f"spike_{i}", bm, spike_mat, smooth=False))
        spikes[-1].location.y = 0.02
    U.key(spike_glow, "default_value", 34, 1.0)
    U.key(spike_glow, "default_value", 40, 3.5, "EXPO", "EASE_OUT")
    U.key(spike_glow, "default_value", 70, 1.2)

    # labels with leader lines
    m_lab = toon.flat("2D_label", P["kk_navy"])
    m_lab2 = toon.flat("2D_label_grey", P["poly_grey"])
    for name, txt, z, mat, f in (("lab_coat", "Keep Klear coat", -0.53, m_lab, 10),
                                 ("lab_steel", "Handrail surface", -0.95, m_lab2, 14)):
        t = U.text(sc, name, txt, 0.1, (1.02, -0.05, z), material=mat, align="LEFT", bold=True)
        ln = rect(sc, name + "_line", 0.3, 0.008, P["kk_navy"], (0.84, -0.05, z))
        dot = disc(sc, name + "_dot", 0.025, P["kk_navy"], -0.05)
        dot.location.x, dot.location.z = 0.68, z
        for ob in (t, ln, dot):
            U.show(ob, f)
            U.key(ob, "scale", f, (0, 1, 1) if ob is ln else (0, 0, 0), "EXPO", "EASE_OUT")
            U.key(ob, "scale", f + 8, (1, 1, 1))
    mag = U.text(sc, "mag", "MAGNIFIED VIEW", 0.07, (-1.55, -0.05, 0.62), material=m_lab2,
                 align="LEFT", bold=False, spacing=1.2)
    U.show(mag, 4)

    # ---- droplet with bacteria inside
    drop = U.empty(sc, "DROP", (-0.2, -0.02, 1.8), size=0.2)
    body = disc(sc, "drop_body", 0.55, "#C9F2D4", 0.01, alpha=0.6, parent=drop)
    rim = disc(sc, "drop_rim", 0.57, "#7FCF98", 0.012, alpha=0.9, parent=drop)
    hl = disc(sc, "drop_hl", 0.09, "#FFFFFF", 0.0, alpha=0.9, parent=drop)
    hl.location.x, hl.location.z = -0.25, 0.25
    U.key(drop, "location", 8, (-0.2, -0.02, 1.8), "QUAD", "EASE_IN")
    U.key(drop, "location", 22, (-0.2, -0.02, 0.05))
    U.key(drop, "scale", 21, (1, 1, 1), "BACK", "EASE_OUT")
    U.key(drop, "location", 22, (-0.2, -0.02, 0.05), "BACK", "EASE_OUT")
    U.key(drop, "location", 30, (-0.2, -0.02, -0.18))
    U.key(drop, "scale", 30, (1.9, 1, 0.42))
    U.key(drop, "scale", 64, (1.9, 1, 0.42), "SINE", "EASE_IN")
    U.key(drop, "scale", 84, (0.0, 1, 0.0))         # evaporates

    germ_mats = [toon.flat("2D_g_green", P["germ_green"]), toon.flat("2D_g_purple", P["germ_purple"]),
                 toon.flat("2D_g_pink", P["germ_pink"])]
    germs = []
    for i in range(6):
        x0 = -0.2 + (i - 2.5) * 0.17 + rnd.uniform(-0.03, 0.03)
        z0 = 1.8 + rnd.uniform(-0.25, 0.25)
        g = germ2d(sc, f"g2d_{i}", (x0 * 0.6 - 0.08, -0.03, z0), rnd.uniform(-0.6, 0.6), germ_mats[i % 3])
        land_x = -0.2 + (i - 2.5) * 0.3
        U.key(g, "location", 8, (x0 * 0.6 - 0.08, -0.03, z0), "QUAD", "EASE_IN")
        U.key(g, "location", 22, (x0 * 0.6 - 0.08, -0.03, z0 - 1.75))
        U.key(g, "location", 34, (land_x, -0.03, -0.25), "BACK", "EASE_OUT")
        U.key(g, "rotation_euler", 22, (0, rnd.uniform(-0.6, 0.6), 0))
        U.key(g, "rotation_euler", 34, (0, rnd.uniform(-0.15, 0.15), 0))
        germs.append((g, land_x))

    # ---- activation + elimination
    m_frag = [toon.flat("2D_frag_" + c.lstrip("#"), c) for c in (P["germ_green"], P["germ_purple"], P["germ_pink"])]
    for i, (g, x) in enumerate(germs):
        props.ring_pulse(sc, f"act_ring_{i}", (x, -0.04, -0.3), 38 + i, radius=0.16, life=12,
                         rot=(math.radians(90), 0, 0), thickness=0.05)
        fb = 48 + i * 4
        for k in range(fb - 8, fb, 2):   # shake
            U.key(g, "rotation_euler", k, (0, rnd.uniform(-0.25, 0.25), 0), "LINEAR")
        U.key(g, "scale", fb - 2, (1, 1, 1))
        U.key(g, "scale", fb + 1, (1.25, 1, 0.8), "EXPO", "EASE_OUT")
        U.key(g, "scale", fb + 5, (0, 0, 0))
        props.ring_pulse(sc, f"pop_ring_{i}", (x, -0.05, -0.25), fb + 1, radius=0.22, life=10,
                         rot=(math.radians(90), 0, 0), thickness=0.04, color="#FFFFFF")
        for k in range(7):
            a = 2 * math.pi * k / 7 + rnd.uniform(-0.3, 0.3)
            fr = disc(sc, f"frag_{i}_{k}", rnd.uniform(0.015, 0.03), "#FFFFFF", -0.04)
            fr.active_material = m_frag[i % 3]
            U.show(fr, fb + 1, fb + 16)
            start = Vector((x, -0.04, -0.25))
            end = start + Vector((math.cos(a), 0, abs(math.sin(a)) * 0.8 + 0.2)) * rnd.uniform(0.25, 0.45)
            U.key(fr, "location", fb + 1, start, "EXPO", "EASE_OUT")
            U.key(fr, "location", fb + 14, end)
            U.key(fr, "scale", fb + 8, (1, 1, 1))
            U.key(fr, "scale", fb + 15, (0, 0, 0))

    # ---- caption
    cap = U.text(sc, "caption", "Bacteria eliminated on the treated surface", 0.14, (0, -0.06, 0.42),
                 material=toon.flat("2D_caption", P["kk_navy"]))
    U.show(cap, 74)
    U.key(cap, "scale", 74, (0, 0, 0), "BACK", "EASE_OUT")
    U.key(cap, "scale", 84, (1, 1, 1))
    ul = rect(sc, "caption_ul", 2.4, 0.02, P["kk_sky"], (0, -0.06, 0.26))
    U.show(ul, 78)
    U.key(ul, "scale", 78, (0, 1, 1), "EXPO", "EASE_OUT")
    U.key(ul, "scale", 90, (1, 1, 1))

    # ---- iris to white
    iris = disc(sc, "iris", 1.0, "#FFFFFF", -0.2, seg=96)
    iris_rim = disc(sc, "iris_rim", 1.04, P["kk_sky"], -0.19, seg=96)
    for ob in (iris, iris_rim):
        U.show(ob, 98)
        U.key(ob, "scale", 98, (0, 1, 0), "EXPO", "EASE_IN")
        ob.location.z = -0.15
        U.key(ob, "scale", 116, (2.6, 1, 2.6))
    return sc
