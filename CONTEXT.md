# Pipeline: one short, start to finish

Each short is `episodes/<slug>/`. Stages run in order; a stage reads only what its skill lists. Status is what exists
on disk: a stage is done when its output exists and (where gated) the owner approved it.

| # | Stage | Skill | Writes (in `episodes/<slug>/`) | Gate |
|---|---|---|---|---|
| 01 | Script | `script` *(to build)* | `01_script/script.md` | **Owner approves the script** |
| 02 | Voiceover | `voiceover` *(to build)* | `02_voice/voice.wav`, `02_voice/words.json` | **Owner approves the read** |
| 03 | Storyboard + stills | `animation` (part 1) | `shots.json`, `shots/*.py`, `out/stills.jpg` | **Owner approves the stills** |
| 04 | Animation | `animation` (part 2) | `renders/<shot>/`, `out/cut.mp4` | one look check (in the skill) |
| 05 | Sound design | `sound` *(to build)* | `05_sound/mix.wav` | — |
| 06 | Master | `animation` assemble with the mix | `out/final.mp4` | — |

Why this order: the voice is the clock. Words are timed once the read is final (02), and every shot, transition and
caption is placed on that clock, so no picture work starts before the voice is approved and none is redone after.

Deliberate deviation from ICM: stage contracts live once in `.claude/skills/<stage>/SKILL.md` (loaded by the agent as
skills) instead of a copied `CONTEXT.md` in every episode folder; episode folders hold only product. One home per
contract, no drift between episodes.
