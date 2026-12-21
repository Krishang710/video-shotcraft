"""Low-res animatic: every Nth frame of every shot + the full sound mix.

    blender -b keepklear_ad.blend -P tools/animatic.py -- [step] [percent] [samples]
    defaults: step 3 (10 fps), 25 %, 4 samples

Writes renders/animatic/frames/####.png, renders/animatic/mix.wav and, if an
`ffmpeg` command is on PATH, renders/KeepKlear_30s_animatic.mp4.
Good for checking timing, motion and sound sync on a machine without a GPU.
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from kk import config as C  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
step = int(argv[0]) if len(argv) > 0 else 3
percent = int(argv[1]) if len(argv) > 1 else 25
samples = int(argv[2]) if len(argv) > 2 else 4

out = os.path.join(C.RENDERS, "animatic")
frames_dir = os.path.join(out, "frames")
os.makedirs(frames_dir, exist_ok=True)
offsets = C.shot_offsets()

for name, _mod, length in C.SHOTS:
    sc = bpy.data.scenes[name]
    sc.render.resolution_percentage = percent
    sc.eevee.taa_render_samples = samples
    if hasattr(sc.render.image_settings, "media_type"):
        sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    for f in range(1, length + 1):
        g = offsets[name] + f - 1
        if (g - 1) % step:
            continue
        path = os.path.join(frames_dir, f"{(g - 1) // step:04d}.png")
        if os.path.exists(path):
            continue
        sc.frame_set(f)
        sc.render.filepath = path
        with bpy.context.temp_override(scene=sc):
            bpy.ops.render.render(write_still=True, scene=sc.name)
        print(f"[animatic] {name} f{f} -> {path}", flush=True)

mix = os.path.join(out, "mix.wav")
ed = bpy.data.scenes["EDIT"]
with bpy.context.temp_override(scene=ed):
    bpy.ops.sound.mixdown(filepath=mix, container="WAV", codec="PCM", format="S16", mixrate=48000)
print("[animatic] audio", mix)

ff = shutil.which("ffmpeg")
if ff:
    mp4 = os.path.join(C.RENDERS, "KeepKlear_30s_animatic.mp4")
    subprocess.run([ff, "-y", "-framerate", f"{C.FPS / step}", "-i", os.path.join(frames_dir, "%04d.png"), "-i", mix,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", mp4], check=True)
    print("[animatic] wrote", mp4)
