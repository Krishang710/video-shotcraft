# Keep Klear by Polyamyna: 30 s anime-style Blender spot

A 30-second, 1920x1080, 30 fps cel-shaded product ad for Blender 5.x. Every shot is Python, so
the whole spot rebuilds from scratch. Shot list, structure and credits: [PRODUCTION_PLAN.md](PRODUCTION_PLAN.md).

```bash
blender -b -P render.py -- film                       # everything -> renders/KeepKlear_30s.mp4 (resumable)
blender -b -P build.py                                # keepklear_ad.blend, to open and play in Blender
blender -b -P tools/stills.py -- s05_application 22   # check stills
blender -b -P tools/animatic.py -- 2 s01_hospital     # rough motion draft
```

Tested with Blender 5.3.1. Regenerate assets with `tools/make_label.py` (Pillow),
`tools/make_sfx.py` (numpy), `tools/mix_sfx.py` (numpy, ffmpeg) and `tools/make_characters.py`.

Fonts: Raleway and Montserrat (SIL OFL 1.1, see `assets/fonts/OFL.txt`). Logos: supplied by the client.
