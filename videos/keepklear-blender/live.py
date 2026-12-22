"""Watch the ad being made, live, in a normal Blender window.

    blender --no-window-focus --factory-startup --python live.py -- <github owner/repo> <branch>

Every 45 s this checks the project's own GitHub branch. When a new version is
pushed it downloads the changed files (listed in live_manifest.json, checked by
SHA-256), rebuilds the changed shot and plays it through the shot's camera.
Between updates it loops through all finished shots. It never touches the mouse
or keyboard and never saves or renders anything. Close the window to stop it.
Log: live.log next to this file.
"""
import hashlib
import importlib
import json
import os
import sys
import threading
import time
import traceback
import urllib.request

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, BRANCH = (argv + [None, None])[:2]
SUB = "videos/keepklear-blender/"
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

S = {"sha": None, "ready": None, "queue": [], "built": {}, "current": None, "until": 0.0, "busy": False, "failed": set()}


def log(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print("[live]", line, flush=True)
    with open(os.path.join(ROOT, "live.log"), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


# ---------------------------------------------------------------- background download thread
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "blender-live-viewer"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def latest_sha():
    refs = get(f"https://github.com/{REPO}/info/refs?service=git-upload-pack").decode("utf-8", "replace")
    for line in refs.split("\n"):
        if line.rstrip("\0").endswith("refs/heads/" + BRANCH):
            return line.split(" ")[0][-40:]
    return None


def digest(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def fetcher():
    while True:
        try:
            sha = latest_sha()
            if sha and sha != S["sha"] and S["ready"] is None:
                base = f"https://raw.githubusercontent.com/{REPO}/{sha}/{SUB}"
                man = json.loads(get(base + "live_manifest.json"))
                changed = {}
                for rel, want in man["files"].items():
                    dest = os.path.abspath(os.path.join(ROOT, rel))
                    if not dest.startswith(ROOT + os.sep) or digest(dest) == want:
                        continue
                    data = get(base + rel)
                    if hashlib.sha256(data).hexdigest() != want:
                        raise ValueError("checksum mismatch: " + rel)
                    changed[rel] = data
                S["ready"] = (sha, man, changed)
                log("downloaded", sha[:8], len(changed), "changed files")
        except Exception as e:
            log("check failed:", repr(e))
        time.sleep(45)


# ---------------------------------------------------------------- Blender side (main thread)
def window():
    return bpy.context.window_manager.windows[0]


def view_area():
    return next((a for a in window().screen.areas if a.type == "VIEW_3D"), None)


def stop():
    if window().screen.is_animation_playing:
        with bpy.context.temp_override(window=window(), screen=window().screen):
            bpy.ops.screen.animation_cancel(restore_frame=False)


def show(sc):
    window().scene = sc
    sc.sync_mode = "FRAME_DROP"
    sc.frame_set(1)
    a = view_area()
    if a:
        sp = a.spaces.active
        sp.region_3d.view_perspective = "CAMERA"
        sp.region_3d.view_camera_zoom = 28
        sp.overlay.show_overlays = False
        sp.show_gizmo = False
        sp.show_region_toolbar = sp.show_region_ui = False
        sp.shading.type = "RENDERED"
        sp.shading.use_compositor = "ALWAYS"
    window().workspace.status_text_set(f"LIVE  |  {sc.name}  |  version {str(S['sha'])[:8]}  |  close this window to stop")
    with bpy.context.temp_override(window=window(), screen=window().screen):
        bpy.ops.screen.animation_play()


def build(mod_name):
    """Fresh import and build of one shot; the old version is thrown away."""
    for m in [m for m in sys.modules if m.split(".")[0] in ("kk", "shots")]:
        del sys.modules[m]
    importlib.invalidate_caches()
    from kk import style
    t = time.time()
    sc = style.finish(importlib.import_module("shots." + mod_name).build())
    sc.eevee.taa_samples = 8
    sc.render.use_motion_blur = False           # keeps the live view fast; the final render has it on
    S["built"][mod_name] = sc.name
    log("built", mod_name, f"{time.time() - t:.0f}s")
    return sc


def tick():
    try:
        if S["ready"]:
            stop()
            sha, man, changed = S["ready"]
            for rel, data in changed.items():
                dest = os.path.join(ROOT, rel)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as fh:
                    fh.write(data)
            S["sha"], S["ready"], S["failed"] = sha, None, set()
            shots = man["finished"]
            shared = any(not r.startswith("shots/") for r in changed)
            touched = [m for m in shots if f"shots/{m}.py" in changed]
            for m in list(S["built"]):
                if shared or m in touched:
                    S["built"].pop(m)
            S["shots"] = shots
            focus = [m for m in man.get("focus", []) if m in shots]
            S["queue"] = list(dict.fromkeys(focus + touched))
            S["until"] = 0
        if S.get("shots") and time.time() > S["until"]:
            if S["queue"]:
                nxt = S["queue"].pop(0)
            else:
                order = [m for m in S["shots"] if m not in S["failed"]]
                if not order:
                    return 5.0
                i = order.index(S["current"]) if S["current"] in order else -1
                nxt = order[(i + 1) % len(order)]
            stop()
            S["current"] = nxt
            try:
                if nxt in S["built"] and S["built"][nxt] in bpy.data.scenes:
                    sc = bpy.data.scenes[S["built"][nxt]]
                else:
                    window().workspace.status_text_set(f"LIVE  |  building {nxt} ...")
                    keep = bpy.data.scenes.get("LIVE_WAIT") or bpy.data.scenes.new("LIVE_WAIT")
                    window().scene = keep
                    sc = build(nxt)
                show(sc)
                secs = (sc.frame_end - sc.frame_start + 1) / 30
                S["until"] = time.time() + max(12.0, secs * 2)      # each shot plays about twice
            except Exception:
                log("could not build", nxt, traceback.format_exc())
                S["failed"].add(nxt)
                S["built"].pop(nxt, None)
    except Exception:
        log("tick error", traceback.format_exc())
    return 1.0


if __name__ == "__main__":
    if not REPO or not BRANCH:
        raise SystemExit("usage: blender --python live.py -- owner/repo branch")
    bpy.context.preferences.filepaths.use_auto_save_temporary_files = False
    log("live viewer started, Blender", bpy.app.version_string)
    threading.Thread(target=fetcher, daemon=True).start()
    bpy.app.timers.register(tick, first_interval=2.0, persistent=True)
