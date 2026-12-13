# Style bible: 3D explainer shorts

Measured from the three references in `_shared/references/` (every frame through `_tools/measure.py`, every 3rd frame
viewed on the contact sheets, transitions viewed at full 30 fps). Every skill reads this file; numbers here are the targets.

## Format
- 1080x1920, 29.97 fps, 27–31 s. Voice starts on frame 0 and runs to ~0.4 s before the end: no intro, no outro, no logo.
- The last frame is a held, calm image (character settles, eyes close, head bows): the loop restarts on the hook.

## Medium
- Photoreal-leaning CG: realistic human characters (Daz-style), real props, PBR materials, shallow depth of field.
  Not stylized, not cartoon, not motion graphics. Faces show simple readable emotion (smile, frown, squint, eyes closed).
- One continuous "world" per section: either a stylised void (glowing blue grid room, used for "the process" beats) or a
  plain real location (desert, shop counter, bedroom, a leg against a blue sky gradient). Locations are simple: one hero
  prop or person, 1–3 supporting props, no clutter.

## Look (frame means, 0–1)
| metric | fake-100 | blank-round | stitches | target |
|---|---|---|---|---|
| luma mean | 0.45 | 0.54 | 0.53 | 0.45–0.55 (bright, never moody) |
| luma p10–p90 | 0.36–0.54 | 0.21–0.69 | 0.46–0.66 | mid-key, few deep blacks |
| contrast (luma std) | 0.20 | 0.15 | 0.21 | 0.15–0.21 |
| pixels < 8% luma | 3.8% | 3.3% | 0.7% | < 4% |
| saturation | 0.26 | 0.24 | 0.44 | 0.25 (people/objects), up to 0.45 (macro body) |
| warmth (R−B) | +0.03 | −0.01 | +0.15 | neutral; warm only for skin macro |

- Lighting: bright soft key + big soft fill (HDRI or sun+sky), soft shadows, no hard noir. Outdoor = clear sun, blue sky.
  Void = blue grid room (#1E4FB0 walls, cyan #3FD0FF glowing grid lines, light floor). Interior = warm practicals.
- Background always defocused (f/1.8–2.8 equivalent); the subject is sharp and fills 40–80% of the frame height.
- Palette per film: one dominant scene colour + skin + one accent (red tub, orange jumpsuit, purple UV light).

## Camera (the core of the style)
- **The camera never stops.** Static frames: 3–10% of frames. Median zoom rate 0.09–0.18 /s (a steady push-in), median
  pan 0.02–0.10 /s. Default move: slow eased push-in on the subject while it acts.
- **A new picture every 1.2–1.7 s** (median gap between transitions 1.24 s / 1.57 s). Inside a sentence the new picture comes
  from a camera move inside the same scene (fast push-in to a detail, pull-back reveal, pedestal up from hands to face, orbit).
  At a sentence break (voice pause 0.2–0.5 s) the scene changes with a transition.
- Fast moves are fast: a push-in or pull-back of 3–10x scale in 0.3–0.9 s, ease-in-out, with strong motion blur.
- Low, close camera; lens 35–50 mm for people, 85–100 mm for macro. Frequent POV-ish angles (over the shoulder, hands
  in foreground, looking down at a counter).
- Macro is used for every "how it works" detail: dissolving ink, paper texture, a bullet in flight, tissue growing.
  Things happen *visibly and physically* in macro (ink fades, cells grow, blood spatters), synced to the word that names them.

## Transitions (measured, 30 fps)
| name | frames | how it looks | used for |
|---|---|---|---|
| whip | 6–10 | both shots smeared by heavy directional blur, camera flicks off subject | scene change mid-paragraph (most common) |
| push-through | 6–8 | camera dives into a surface (liquid, object); bright blur/white-out, comes out inside | going inside something |
| card flip | 6–8 | frame turns 90° about the vertical axis over black, next shot turns in | sentence break, change of topic |
| dissolve | 5–6 | plain cross-fade | time passing, same character in a new place |
| fly-back | 10–15 | continuous radial-blurred pull-back from subject then travel to next subject | cause → effect in one location |
| defocus whip | 6 | focus drops to full blur while panning, next shot resolves from blur | close-up → face reaction |

About 1 transition per 1.5 s overall; 30–40% of them are in-scene camera moves, not edits.

## Captions
- Every word is captioned in 1–4-word chunks (median 2), one chunk on screen at a time, no animation, hard switch on the
  first word of the next chunk. Chunks break at punctuation and natural phrase boundaries ("$1 bills" / "in bleach").
- White (#FFFFFF), bold humanist sans (Verdana Bold look; use DejaVu Sans Bold), black outline 3 px at 1080 w, no box,
  no shadow. Cap height ≈ 3.0% of frame height (~58 px). Centre at 78% of frame height, horizontally centred.
- Some videos (stitches) have no captions; default is captions on.

## Story beats ↔ picture
- Hook (0–1 s): the very first frame shows the subject in action (bill already held over the tub, rifles already raised,
  needle already in the wound). No establishing shot without action.
- Each clause gets its own picture; the picture shows the literal noun/verb being said at that moment
  ("bleach" → bleach bottle in frame; "ink dissolves" → ink disappearing; "printer" → printer).
- Ending: the consequence on a person (arrest, sleeping, healed leg walking away), held calm 1–2 s.
