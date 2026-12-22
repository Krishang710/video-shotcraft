# Keep Klear by Polyamyna: 30-second animated spot, production plan

**Format:** 1920x1080, 16:9, 30 fps, exactly 900 frames (30.0 s). Stereo AAC audio, H.264 MP4.
**Look:** 3D anime-style cel shading with clean ink outlines, modern sets, cinematic camera work.
**Tool:** Blender 5.x (scripts tested headless on Blender 5.3.1), rendered in EEVEE.

Each of the 8 shots lives in its own Blender scene and its own Python file, so you can build,
preview and polish one shot without touching the others. Everything shared (Jake, the
hospital, the bottle, the toon shader, the palette, the timing) comes from one place in `kk/`,
which keeps the spot consistent from start to finish.

> **Brand spelling.** The product is **Keep Klear** (two words) by **Polyamyna**. All on-screen copy uses
> that spelling. The logo artwork (mark, Keep in bold navy, Klear in light sky blue, and the Polyamyna logo)
> comes from the files supplied in the project.

---

## 1. Timeline

| # | Shot | Time | Frames | What happens | In → out transition |
|---|------|------|--------|--------------|---------------------|
| 1 | Hospital | 0.0–4.0 s | 1–120 | Jake walks a bright corridor, rests his hand on the steel rail | Opens on the corridor → **match cut** on the hand contact |
| 2 | Contamination | 4.0–7.5 s | 121–225 | Macro world: bacteria pop up around his giant fingers, leap onto his skin as he lifts his hand | Match cut in → **push into a germ** until its dark body fills the frame |
| 3 | Sick in bed | 7.5–11.0 s | 226–330 | Night, Jake in bed: fever blush, thermometer, cold towel, sweat drop, a cough | Opens dark (dark match) → **push into the lamp light**, frame blooms white |
| 4 | Question + reveal | 11.0–15.5 s | 331–465 | "What if we could **prevent** this?", words blast away, bottle spins up out of a ring of light, "Introducing Keep Klear" | Opens on white → **whip pan** right |
| 5 | Application | 15.5–20.0 s | 466–600 | Bottle mists a microfibre cloth, a gloved hand wipes the rail, a glossy coat follows; 5:00 → 0:00 timer, READY | Whips in from the left → **graphic match** on the rail |
| 6 | Protection | 20.0–23.0 s | 601–690 | A visitor sneezes; slow-mo droplets land on the treated rail; each impact makes the coat ripple sky blue | Same rail → **zoom-through** into the surface |
| 7 | Science | 23.0–27.0 s | 691–810 | 2D cross-section: coat + nano-structure, droplet lands, bacteria settle, coat activates, bacteria burst | Continues the zoom → **iris to white** |
| 8 | Finale | 27.0–30.0 s | 811–900 | Opens on the white label and pulls back to a hero product shot; logo lock-up, tagline, 1 s hold | End |

There are no cross dissolves. Every scene change is a hard cut hidden inside camera motion
(match cut, push-through, whip pan, graphic match, iris). This is what makes the spot feel
continuous and "directed" rather than edited.

---

## 2. How to run it

```bash
cd videos/keepklear-blender

# 1. build every shot + the edit into keepklear_ad.blend
blender -b -P build.py

# 2. quick storyboard stills (25% res) to check framing
blender -b -P tools/stills.py -- all            # or: -- s05_application

# 3. full-quality frames (resumable; run on several machines at once if you like)
blender -b keepklear_ad.blend -P render.py -- frames

# 4. assemble frames + music + sound effects into renders/KeepKlear_30s.mp4
blender -b keepklear_ad.blend -P render.py -- assemble

# fast whole-spot preview at 50% / 8 samples, straight to MP4
blender -b keepklear_ad.blend -P render.py -- preview
```

Open `keepklear_ad.blend` in Blender, choose the **EDIT** scene in the top bar and press Space to
play the whole spot live with audio, or choose any `S0x_…` scene to work on one shot.

Rebuild after changing a script: `blender -b -P build.py` (or `-- s03_sick_in_bed` for one shot).
The `.blend` is generated, so make lasting changes in the Python files, or treat the `.blend`
as the master once you start hand-animating and stop re-running `build.py`.

**Render time.** On a recent GPU, EEVEE at 1080p and 64 samples takes about 1–3 s a frame,
so the full 900 frames take roughly 15–45 minutes. Set `KK_PREVIEW=1` for half-resolution,
8-sample previews.

### Folder layout

```
keepklear-blender/
  build.py, render.py          entry points
  kk/config.py                 timing, resolution, palette, Jake's colours, fonts, music
  kk/util.py                   scene setup, keyframe/easing helpers, cameras, lights, mesh primitives
  kk/toon.py                   cel shader, outlines, gradient backgrounds, label shader
  kk/jake.py                   Jake: rig, body, face, expressions, walk cycle
  kk/sets.py                   hospital corridor, bedroom, product studio, rail coating
  kk/props.py                  bottle, bacteria, droplets, gloved hand, countdown HUD, logo lock-up, FX
  kk/audio.py                  music + SFX spotting (frame-accurate cue list)
  shots/s01…s08_*.py           one file per shot
  tools/stills.py              storyboard stills
  tools/make_label.py          product label texture
  tools/make_sfx.py            synthesised sound effects
  assets/brand, fonts, audio   logos, Raleway (OFL), label, SFX
```

---

## 3. Style bible

**Cel shader** (`kk/toon.py → toon()`), used on every 3D surface:

1. A white Diffuse BSDF goes through **Shader to RGB**, then a **Constant** colour ramp, which
   gives a hard two-tone split between the light colour and a hand-picked shade colour (never a
   plain darker version of the base, which looks muddy). `three_tone=True` adds a mid band.
2. **Rim light**: Layer Weight (Facing) through a constant ramp, screened on top, so silhouettes
   pop against bright hospital whites.
3. **Hard specular** for metal and plastic: Glossy BSDF through Shader to RGB, clipped to a crisp
   highlight shape.
4. **Patterns** drawn as hard ink lines: `rings` (fingerprints), `streaks` (brushed steel), `dots`.
5. Output is an Emission shader, so colours land exactly as picked.

**Outlines:** inverted hull (Solidify, flipped normals, back-face-culled dark navy `#1B1E33`
material). This works in EEVEE and Cycles, survives motion blur and costs almost nothing. The
line weight is set per object (characters 4–5 mm, props 2–4 mm, macro objects scaled up).

**Colour management:** View Transform **Standard**. AgX and Filmic desaturate flat anime colours.

**World lighting:** the camera sees the background colour, but surfaces only get a dim ambient
fill (Light Path → Is Camera Ray). The scene's own key, fill and rim lights decide where the
light/shade line falls, which is what keeps cel shading graphic.

**Palette** (`kk/config.py`): brand navy `#1D2357`, brand blue `#323C95`, sky `#72C6EB`,
Polyamyna grey `#61767F`. Germs are the only saturated "villain" colours (green `#8BD448`,
purple `#9B5DE5`, pink `#F15BB5`), so the eye reads them instantly as the threat. Sky blue
always means Keep Klear (coat, rings, sparkles, UI).

**Motion language:** pop-ins use Back easing (overshoot), camera moves use Expo or Sine
ease-in-out, and nothing moves linearly except baked cycles. Motion blur is on (180° shutter).

---

## 4. Character: Jake

| Trait | Locked value |
|-------|--------------|
| Height | 1.78 m, anime proportions (about 6.8 heads, head scale 1.1) |
| Hair | Short, swept brown `#6B4226`, shade `#3E2414`, clumped locks with a fringe |
| Eyes | Large warm-brown anime eyes, white highlight, thick upper lash line |
| Outfit | Mustard hoodie `#E3A72F` (his signature colour, readable at any size), white tee collar, blue jeans `#3B5378`, white sneakers |
| Skin | `#F6D2B8` / shade `#D99C86` |

All of this lives in `config.JAKE` and `kk/jake.py`. **Every shot calls the same `jake.build()`**,
so he cannot drift between shots. The visitor in shot 6 uses the same builder with a different
`look` (black hair, green hoodie).

**Rig:** a real armature (spine, chest, neck, head, pelvis, shoulders, arms, legs). Legs are IK
with planted feet, and arms switch between FK and IK (`J.ik("arm.L", frame, 0..1)`) so a hand
can lock onto the rail. Controls are empties under the character root. Helpers:

* `J.walk(f0, f1, distance)`: procedural walk with foot planting, hip bob/sway, counter-swinging arms and ease-in/out by distance (no foot sliding).
* `J.rot(bone, frame, (x, y, z))`: pose a bone in degrees.
* `J.place("hand_IK.L", frame, loc)`, `J.hips(frame, loc, rot)`.
* `J.expression(frame, "neutral" | "happy" | "sick" | "inhale" | "sneeze" | "surprise")`: eyes, brows, mouth and fever blush.
* `J.attach(obj, "head")`: props that follow a bone (thermometer, towel, sweat drop).

**Upgrading Jake to a sculpted or VRoid model.** The procedural Jake is a clean, consistent
proxy that renders the whole spot today. For a hero-quality face and cloth folds:

1. Model or generate the final Jake (Blender sculpt, or VRoid Studio → VRM → the *VRM Add-on for
   Blender*) using the locked values above as the model sheet. Render `tools/stills.py` of shot 1
   or 3 to use as a turnaround reference.
2. Skin the mesh to the existing `Jake_rig` bone names, or retarget your rig to them, then hide
   the proxy parts (`Jake_*` meshes).
3. Re-use the toon materials from `kk/toon.py` on the new mesh so the shading matches the sets.
4. All shot animation keeps working because it drives the rig controls, not the mesh.

Do not use the supplied anime portrait (the image with a watermark) as a texture or a direct
likeness. It is a watermarked stock preview, which is fine as mood reference only.

---

## 5. Shot-by-shot breakdown

### Shot 1: Hospital (`shots/s01_hospital.py`, f1–120)
* **Story beat:** ordinary moment, ordinary touch. Calm, bright, clean, which sets up the irony.
* **Set** (`sets.hospital`): 30 m corridor, mint wainscot band, sky-blue floor wayfinding stripes,
  ceiling light panels with area lights, numbered doors with glass slits, hanging "WARD B"
  signs, art panels, sanitiser station, benches, plants, a bright window at the end for depth and
  a backlit silhouette. The steel handrail (with bumper and brackets) runs the full length on
  Jake's left.
* **Action:** Jake is mid-stride at f1, walks 3.16 m (whole strides, so he stops with both feet
  planted), slows from f70, reaches with his left hand f84–98 (FK → IK blend, palm turns down),
  leans into the rail and glances at his hand.
* **Camera:** 30 mm, low (0.7 m) 3/4 front, drifting back with him with subtle handheld noise;
  from f84 an Expo push-in to 55 mm and f/2 that ends on his hand on the rail.
* **Lighting:** warm-white sun through the ceiling, character key from camera left, cool rim from
  the rail side.
* **Transition out:** match cut. Shot 2's first frame frames the same contact at macro scale.

### Shot 2: Contamination (`shots/s02_contamination.py`, f1–105)
* **Scale trick:** the rail is rebuilt about 40x larger (radius 1 m) with brushed-steel ink streaks,
  and Jake's fingers are 0.34 m cylinders wrapped over it with fingerprint ridges. Shallow depth
  of field (f/1.4) and floating specks sell the microscope scale.
* **Bacteria** (`props.germ`): three designs (green rod with flagella and spots, purple spiky
  cocci cluster, pink variant), each one mesh with material slots and shared mesh data so
  dozens cost little. Angry cartoon eyes make them read as villains in under a second. They
  wobble forever through F-curve noise modifiers.
* **Action:** 34 germs pop up (Back easing) in a ripple spreading outward from the fingers
  (f3–35). From f42 the hand peels off the rail. Twelve "jumper" germs leap in arcs onto the
  undersides of his fingers (baked per frame against the hand's real motion, so they stick).
* **Camera:** grazing macro push-in, tilt up with the hand, then an Expo dive into one jumper
  germ until it fills the frame.
* **Transition out:** the dark germ fills the frame → hard cut to the dark bedroom.

### Shot 3: Sick in bed (`shots/s03_sick_in_bed.py`, f1–105)
* **Set** (`sets.bedroom`): night-blue walls, bed with headboard, lumpy duvet (procedural folds
  around his body), pillow, nightstand with warm lamp, tissues (box and crumpled ones on the
  floor), water glass, moonlit window and curtains.
* **Jake:** the same rig lying on his back (root rotated -90° on X). Expression `sick` (heavy
  eyelids, fever blush, small mouth), thermometer, cold towel, anime sweat drop, slow heavy
  breathing, a cough at f58 (chin tuck, eyes squeeze).
* **Camera:** overhead "god shot", slowly rotating about 25° and rising, which reads as lonely and
  heavy. From f80 it turns and rushes into the lamp.
* **Light:** cold blue moonlight key against the warm lamp: sickness versus comfort.
* **Transition out:** the lamp shade's emission is keyed from 1.4 to 12 while the camera pushes in,
  so the frame blooms to white. Cut to shot 4's white set.

### Shot 4: Question + product reveal (`shots/s04_reveal.py`, f1–135)
* **Set** (`sets.studio`): white-to-sky gradient sweep, white pedestal with a glowing sky-blue
  ring, the same studio as the finale.
* **Kinetic type:** "What if we could / prevent this?" in Raleway Bold, navy, with "prevent"
  in sky blue. Each word is a live 3D text object laid out by measuring real glyph widths, so it
  stays centred whatever the copy. Words pop in with overshoot every 5 frames.
* **Reveal:** f50 the words blast outward past the camera (Expo), a shockwave ring expands,
  the pedestal ring flares (emission 1 → 6), three ring waves roll out, and the bottle spins
  2 turns up from scale 0 with Back easing (f58–76), settling at f88. Glints twinkle around it.
  A narrow area light sweeps across (f84–112), sliding a hard highlight over the glossy toon
  body: the classic product "glint pass".
* **Bottle** (`props.bottle`): lathed body, wrap-around label texture, navy trigger head with sky
  trigger. The label is generated from the brand assets by `tools/make_label.py`. Drop the real
  packaging artwork in as `assets/brand/label.png` (2:1, wraps 360°) and every shot updates.
* **Type:** "INTRODUCING" (wide tracking, light weight) + Keep Klear lock-up pop in above the
  bottle (f92–106).
* **Camera:** slow push on the type, re-frames to the product, slow orbit, then an Expo whip pan
  right (f126–135) with motion blur.

### Shot 5: Application (`shots/s05_application.py`, f1–135)
* **Set:** the same hospital corridor and rail as shot 1 (same builder), so the audience knows
  where we are.
* **Action:** whip-in from the left (finishing shot 4's whip). The bottle swings in and mists the
  cloth (26 droplets, f6–20). The gloved hand (nitrile blue glove, teal scrubs, microfibre cloth
  draped over the rail) wipes f20–84 with scrub wobble.
* **Coating** (`sets.coating`): a thin shell around the rail whose origin is at its start, so
  keying scale X "paints" it on exactly under the cloth's trailing edge. Its look is a fresnel
  sky-blue sheen with a keyable glow. Sparkles trail the cloth. It "dries" from glow 0.35 to 0.08.
* **Drying countdown** (`props.countdown_hud`): a camera-locked HUD (real 3D, so it gets motion
  blur): white disc, track ring, a sky-blue ring that drains (curve bevel end keyed), digits
  stepping 5:00 → 0:00 in 15-second steps (one text object per value, so no frame-change scripts
  are needed), "DRYING" label, then a green check and "READY" pop.
* **Camera:** close 3/4 follow on the cloth at 40 mm, f/2.8, then pulls back to 32 mm to show the
  whole treated rail for the timer.

### Shot 6: Protection (`shots/s06_sneeze.py`, f1–90)
* **Set:** same corridor, rail already coated (`hospital(coated=True)`).
* **Visitor:** the same character builder with the visitor look, facing the rail. Nose twitch →
  inhale (head and chest back, arms lift, f20–38) → sneeze snap at f40 (Expo), with a small
  camera kick.
* **Droplets:** 46 translucent droplets with ink outlines leave the mouth on eased ballistic arcs
  (fast out, slowing, which gives a slow-motion feel). 30 land on the rail, squash into splats
  and each fires a sky-blue ripple ring (plus sparkles). The whole coat flashes (glow 0.06 →
  0.55) to show it working. The rest drift past toward the floor.
* **Camera:** 3/4 from down the corridor, then from f48 eases toward the impact zone and pushes
  in (35 → 50 mm).

### Shot 7: Scientific visualisation (`shots/s07_science_2d.py`, f1–120)
* **Style switch:** flat, unlit shapes and an orthographic camera, so it is clean 2D motion
  graphics, built in the same Blender file so it cuts seamlessly. The ortho zoom 7 → 4.2
  continues shot 6's push.
* **Layout:** steel substrate with brushed lines, the Keep Klear coat band, a row of nano-spikes
  (keyable glow), labels with leader lines ("Keep Klear coat", "Handrail surface") and a
  "MAGNIFICATION ×10,000" readout.
* **Action:** droplet with 6 flat cartoon bacteria falls and splats (f8–30). The bacteria settle
  onto the spikes (Back easing), the coat activates (spike glow 1 → 3.5, rings, f34–46), each
  bacterium shakes, swells and bursts into 7 fragments with a white pop ring (f46–76), and the
  droplet evaporates. Caption "Bacteria eliminated on the treated surface" with an underline wipe.
* **Transition out:** white iris with a sky-blue rim opens from the centre and fills the frame.

### Shot 8: Finale (`shots/s08_finale.py`, f1–90)
* **Set:** the same studio and lights as shot 4 (consistent product look), bottle on the left
  third, lock-up on the right.
* **Camera:** opens tight on the white label (matching the white iris), pulls back to the hero
  framing in 16 frames (Expo), then a slow push. A light sweep and glints play across the bottle.
* **Lock-up** (`props.logo_lockup`): Keep Klear mark (supplied PNG) flips in, then "Keep" (Raleway
  Bold, navy) and "Klear" (Raleway Light, sky), measured and centred automatically. "by" and the
  supplied Polyamyna logo follow, then a sky underline and the tagline. Hold the full end card
  for at least 1 s (f60–90).

---

## 6. Text and logo rules

* Wordmark text is live Raleway (SIL Open Font License, included), which matches the supplied
  Keep Klear logo and stays sharp at any size. The mark and the Polyamyna logo come from the
  supplied PNGs (white keyed out of the Keep Klear JPEG).
* The supplied Keep Klear JPEG is cropped on the right edge (the "r" is cut off), so it is not
  used directly. Ask the client for a vector (SVG/AI/EPS) logo; it can replace the mark PNG.
* Keep the logo on light backgrounds (navy and sky both disappear on dark navy).
* `config.TAGLINE` is a placeholder ("Keep it clear."). Set the approved line, or "" to remove it.

---

## 7. Sound

* **Music:** `house-vibez.mp3` from this repo's library (Mixkit Stock Music Free License, free
  for commercial use, no attribution needed). Set `KK_MUSIC=/path/to/track.mp3` to swap it.
  Volume automation keeps it low (0.32) under the problem, dips under the question, then opens up
  (0.85) on the reveal and fades by 30.0 s.
* **Sound effects:** 19 effects synthesised by `tools/make_sfx.py` (whooshes, whip, boom, germ
  bloops and pops, plips, heartbeat, riser, spray, cloth wipe, timer ticks, READY chime,
  shimmer, zap, logo sting, inhale, sneeze) and spotted frame-accurately in `kk/audio.py`.
* **Replace before delivery:** `sneeze.wav` is a synthetic placeholder; swap in a real recorded
  sneeze (keep the file name). Library sounds from Freesound or similar can replace any file in
  `assets/audio/sfx/` with the same name.

---

## 8. Polish pass (after the first full render)

1. **Character:** swap in the sculpted/VRoid Jake (section 4). Add secondary motion on the hood
   strings and hair (a Wiggle bone or Damped Track chain).
2. **Glow:** add a Glare node (Bloom) in the compositor for the rings, sparkles and lamp
   push-in.
3. **Smears:** on the whip pans (f126–135 of shot 4, f1–8 of shot 5), add 2–3 frames of
   stretched "smear" geometry or speed lines for an anime-style whip.
4. **Timing:** play the EDIT scene against the music and nudge cuts to the beat (the track is
   about 123 BPM, so a beat is about 14.6 frames).
5. **Background extras:** blurred nurses or patients walking in the far corridor in shot 1 (use
   the same character builder with other looks).

---

## 9. Before this goes public

* **Claims review.** "Bacteria eliminated on the treated surface" and the countdown's "dries in 5
  minutes" are product claims. Antimicrobial claims are regulated (for example EPA in the US, the
  Biocidal Products Regulation in the EU, and ASA/CAP in the UK). Have Polyamyna confirm the
  wording and any required disclaimer (an on-screen footnote can be added to shot 7 or 8).
* **Packaging:** replace the generated label with the real product artwork and bottle shape.
* **Music licence:** confirm the chosen track's licence covers paid advertising in your markets.

---

## 10. Look v2: hand-drawn TV-anime style (`KK_STYLE=mob`)

Storyboard v2 (`renders/storyboard_mob.png`) uses a second look, inspired by the energy of
*Mob Psycho 100*. It uses only original designs: no characters or artwork from the show.
Switch it on with `KK_STYLE=mob` for any command (build, stills, render). `kk/style.py` holds it:

* **Ink lines:** about twice as thick, and they "boil": line weight jitters on every second frame.
* **On twos:** every animation curve gets a Stepped modifier, so each pose holds for 2 frames,
  like TV anime. Motion blur is off and depth of field is shallower.
* **Painted texture:** a soft brush-noise over every flat colour.
* **Psychedelic backgrounds on emotional beats:** a sickly swirl behind the germ reveal (shot 2),
  speed lines behind the question and a brand-blue swirl burst on the bottle reveal (shot 4),
  and a speed-line freeze on the sneeze (shot 6).
* **Jake detail pass** (both looks): iris and pupil with two highlights, lower lashes, nose line,
  inner ears, a hair curl on the crown, anime gloom lines when sick, kangaroo pocket, ribbed
  cuffs, drawstring tips, a tee hem, jean side seams and rolled hems, sneaker stripes, laces and
  heel tabs, and a wristwatch.
