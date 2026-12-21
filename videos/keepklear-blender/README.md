# Keep Klear by Polyamyna: 30 s anime-style Blender spot

Procedural Blender 5.x project for a 30-second, 1920x1080, 30 fps cel-shaded product ad.
Every shot, the character, the sets, the product, the motion graphics and the audio spotting
are Python, so the whole spot rebuilds from scratch with one command and stays consistent.

* **Plan, shot breakdown, style bible:** [PRODUCTION_PLAN.md](PRODUCTION_PLAN.md)
* **Storyboard:** `renders/storyboard.png` (rendered from these scripts)

```bash
blender -b -P build.py                                   # -> keepklear_ad.blend (8 shots + EDIT)
blender -b -P tools/stills.py -- all                     # storyboard stills
blender -b keepklear_ad.blend -P render.py -- frames     # full-quality PNG frames
blender -b keepklear_ad.blend -P render.py -- assemble   # -> renders/KeepKlear_30s.mp4
```

Tested headless with Blender 5.3.1 (`pip install bpy==5.3.1` also works for scripting).
Optional regeneration: `python tools/make_label.py` (Pillow), `python tools/make_sfx.py` (numpy).

Fonts: Raleway (SIL OFL 1.1, see `assets/fonts/OFL.txt`). Logos: supplied by the client.
