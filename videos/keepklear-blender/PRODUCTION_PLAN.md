# Keep Klear by Polyamyna: 30-second anime spot

**Format:** 1920x1080, 30 fps, exactly 900 frames (30.0 s), H.264 at about 50 Mbps, stereo AAC. Sound effects only, no music.
**Look:** finished TV-anime look: detailed anime characters, cel shading, ink lines, painted backgrounds, glow and grade.

| # | Shot | Frames | What happens | Out-transition |
|---|------|--------|--------------|----------------|
| 1 | Hospital | 1-120 | Jake walks the corridor and rests his hand on the steel rail | match cut on the hand |
| 2 | Contamination | 121-225 | Macro view: germs pop up around his hand and jump onto his palm | dive into a germ |
| 3 | Sick in bed | 226-330 | Fever, towel, thermometer, a weak cough | push into the lamp, frame blooms white |
| 4 | Question and reveal | 331-465 | "What if we could prevent this?", then the bottle spins up | whip pan |
| 5 | Application | 466-600 | A cleaner pours Keep Klear on a microfibre cloth and wipes the rail; 5:00 drying timer, READY | graphic match on the rail |
| 6 | Protection | 601-690 | A visitor sneezes, droplets land on the treated rail | zoom into the surface |
| 7 | Science | 691-810 | 2D cross-section: the coat eliminates the bacteria | iris to white |
| 8 | Finale | 811-900 | Pull back from the label to the hero shot, logos and tagline | end |

There are no cross dissolves. Each shot is one file in `shots/` and one Blender scene.

## Where things live

* `kk/config.py`: timing, palette, on-screen copy, drying minutes, bitrate.
* `kk/anime.py`: the cast: loading, cel materials, poses, hands, expressions, walk cycle.
* `kk/toon.py`, `kk/style.py`: cel shader and ink lines; glow, grade, speed-line backgrounds.
* `kk/sets.py`, `kk/props.py`: corridor, bedroom, studio; bottle, cloth, germs, ribbons, timer, logos.
* `tools/mix_sfx.py`: the sound cue sheet and mixer. `kk/audio.py` puts the mix on the timeline.
* `tools/stills.py`, `tools/animatic.py`: check stills and a rough motion draft.

## Cast

Jake, the visitor and the cleaner are built from two CC0 sample models made with VRoid Studio
(`HairSample_Male` and `Sakurada_Fumiriya`, from github.com/madjin/vrm-samples; the licence
fields inside both files say CC0 with commercial use allowed). `tools/make_characters.py`
re-rigs and recolours them into `assets/characters/`. Every shot loads the same files, so a
character looks identical everywhere.

## Sound

The mix uses the client's own sound-effects folder (whooshes, risers, hits, clicks, clock, the
sneeze) plus a few small foley sounds from `tools/make_sfx.py`. Rebuild it with
`python tools/mix_sfx.py "<SFX folder>"`. The client's source files are not in the repository.

## Before it goes public

* "Bacteria eliminated on the treated surface" and the 5-minute drying time are product claims.
  The client's poster says the Health Canada registration is under review and claims follow the
  approved label, so the wording needs Polyamyna's sign-off. The end card carries a condensed
  version of the poster's small print.
* Check the licences of the downloaded sound effects for advertising use.
