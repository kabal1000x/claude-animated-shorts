---
name: animation
description: Stages 03-04 (and 06 master) of a short - storyboard on the voice clock, Blender scenes and look-dev stills for the owner's approval, then frame renders and the cut with transitions and captions. Use after the voiceover is approved, or to re-cut with the sound mix.
---

# Animation: storyboard → stills (gate) → frames → cut

## Inputs
- Working: `episodes/<slug>/01_script/script.md`, `episodes/<slug>/02_voice/voice.wav`, `02_voice/words.json`
  (approved read; `words.json` = `[{"w","s","e"}]`, the clock).
- Reference: `_shared/style.md` (all look, camera, transition and caption targets; do not restate them, follow them).

Do NOT load: reference videos or their sheets (the measurements are already in style.md), other episodes.

## Process

### 1. Storyboard → `episodes/<slug>/shots.json` (format: top of `scripts/timeline.py`)
- Read the words with their times. Cut the read into shots: a new picture every 1.2–1.7 s; at each sentence break
  (voice gap ≥ 0.2 s) change scene with a transition (whip / push / flip / dissolve / defocus); inside a sentence get the
  new picture from a camera move in the same scene (fast push-in to a detail, pull-back reveal, rise from hands to face).
- Each clause shows its literal noun/verb at the moment it is said. Shot 1 starts mid-action (the hook).
- Every shot moves (eased push-in by default). Fast moves 0.3–0.9 s with motion blur; macro for every "how it works".
- Write `captions`: 1–4-word chunks (median 2) that concatenate to the transcript; break at punctuation and phrases.
- Each shot gets a one-line `what` (subject, action, camera move, the word it lands on).

### 2. Assets
- List every character and prop. Search Sketchfab first: `python _tools/sketchfab.py search "<thing>"`, prefer CC-BY,
  realistic, low face count; `python _tools/sketchfab.py get <uid> <name>` (cached, credited in `assets/CREDITS.md`).
- People: rigged realistic humans (Renderpeople "Rigged" series: body + face bones for jaw/eyelids/brows/mouth).
- Build what Sketchfab lacks in the set script with primitives + procedural materials (paper, liquid, grids).

### 3. Scenes → `episodes/<slug>/shots/`
- `_set.py`: the shared set(s) (environment, lights, props, materials, rig helpers). `sNN.py`: `build(S)` for one shot.
- `S` is `scripts/lib.py` (+ `S.dur`, `S.h_in`): `reset`, `load(name, height|length)` (normalised, bottom-centred),
  `rig`, `pose`, `keys(obj, path, [(t, v)])` (eased), `node_key`, `camera(lens, fstop)` → (cam, target) with DOF on
  target, `shake`, `mat`, `water` + `clear(obj)` for anything transparent, `recolor`, `hex_rgb`, `add`, `sky`,
  `studio`, `area`, `grid_room`. Hands: IK on the forearm (`lowerarm_*`, chain 2) to an empty; parent the empty to the
  held object so the hand follows it.
- Times in a shot script are shot seconds; `S.h_in + x` = x seconds after the shot's first spoken instant.

### 4. Stills → owner gate
`python .claude/skills/animation/scripts/render.py episodes/<slug> <shot> --stills a,b` for 2 key instants per shot
(start and end of the move), then `python .claude/skills/animation/scripts/stills_sheet.py episodes/<slug>`.
Send `out/stills.jpg` to the owner with one line per shot. **Stop. No frame renders before the owner approves.**
Owner feedback is fixed in the scripts and only the affected stills are re-rendered (delete stale stills first).

### 5. Frames
`python .claude/skills/animation/scripts/render.py episodes/<slug> <shot>` per shot (resumes; ~18 s/frame at the
720x1280 / 24-sample default on 4 CPU cores, so ~5 h for 30 s; a GPU machine is ~20x faster). Run all shots in one
background job.

### 6. Cut
`python .claude/skills/animation/scripts/assemble.py episodes/<slug>` → `out/cut.mp4` (upscale to 1080x1920,
transitions, captions, voice). After stage 05 the same command picks up `05_sound/mix.wav`: `--out final.mp4`.

## Outputs
`shots.json`, `shots/*.py`, `out/stills.jpg` (stage 03); `renders/` (ignored), `out/cut.mp4` (04); `out/final.mp4` (06).

## Check (one, after the cut)
`python _tools/measure.py episodes/<slug>/out/cut.mp4 --out episodes/<slug>/out/check --no-audio`, open its
sheets once, and compare its look and camera numbers with the tables in `_shared/style.md`. Fix causes in the shot scripts, re-render only those frames.

## Known causes (fixed at the source; keep it that way)
- glTF bone tails are guessed on import → IK misses the wrist. `lib.load` imports with `bone_heuristic="TEMPERANCE"`.
- Camera near clip 10 cm hides macro subjects → `lib.camera` sets 3 mm.
- Transparent objects block light (no caustics) → subjects under/behind them go black. Use `S.clear(obj)`.
- A closed liquid volume around camera/subject goes black → model liquids as a surface (disc at the waterline).
- White subjects filling the frame clip under AgX → lower `view_settings.exposure` in that shot only.
