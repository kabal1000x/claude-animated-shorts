# claude-animated-shorts

A workspace that turns a topic into a ~30 s vertical 3D explainer short in the style measured in `_shared/style.md`:
script → voice → storyboard and stills → Blender animation → sound → final MP4. Folder structure is the pipeline
(ICM: numbered stages, one contract per stage, plain files as state). Rules for working here: `CLAUDE.md`.

## Where things live

| Path | What |
|---|---|
| `CONTEXT.md` | The pipeline: stage order, contracts, owner gates. Start here for any episode work. |
| `.claude/skills/<stage>/SKILL.md` | Stage contracts (inputs, process, outputs, check) + their scripts. |
| `_shared/style.md` | The style bible: measured targets every stage follows (factory, stable). |
| `_shared/references/<slug>/` | Reference shorts and their measurements (frames.csv, shots.json, words.json, audio.json). |
| `_tools/` | Repo-wide scripts: `measure.py` (measure a video), `sketchfab.py` (find/download models). |
| `assets/` | Downloaded models (git-ignored, re-fetched by `sketchfab.py`); `assets/CREDITS.md` is tracked. |
| `episodes/<slug>/` | One folder per short (the product). Numbered stage outputs, `shots/`, `renders/` (ignored), `out/`. |

## Where to go

| Task | Read |
|---|---|
| Make a new short / continue one | `CONTEXT.md`, then the current stage's skill |
| Add a reference / re-measure the style | `_tools/measure.py` docstring, then update `_shared/style.md` |
| Find or add a 3D asset | `_tools/sketchfab.py` docstring |

## Setup (once per machine)

`pip install -r requirements.txt` (Blender runs as the `bpy` module, CPU Cycles). Network: Sketchfab API with its
token, Hugging Face (Whisper model), ElevenLabs and Epidemic Sound connectors.
