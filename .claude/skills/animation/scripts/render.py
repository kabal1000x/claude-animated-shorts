"""Render one shot of an episode with Blender (bpy module).

  python .claude/skills/animation/scripts/render.py episodes/<slug> <shot> --stills 0.2,0.5,0.9   # look-dev stills
  python .claude/skills/animation/scripts/render.py episodes/<slug> <shot>                         # all frames

The shot script episodes/<slug>/shots/<shot>.py defines build(S): S is lib.py plus S.dur (rendered seconds incl.
handles) and S.h_in (handle before the shot's first spoken instant, so S.h_in + x = x seconds into the shot proper).
Frames -> episodes/<slug>/renders/<shot>/NNNN.png (existing frames are skipped, so a killed render resumes).
Stills -> episodes/<slug>/renders/stills/<shot>_<t>.png.
"""
import argparse, importlib.util, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bpy
import lib, timeline

ap = argparse.ArgumentParser()
ap.add_argument("ep"); ap.add_argument("shot")
ap.add_argument("--stills", help="comma-separated shot-proper seconds")
ap.add_argument("--samples", type=int, default=24)
a = ap.parse_args()

ep = Path(a.ep).resolve()
sys.path.insert(0, str(ep / "shots"))   # shot scripts may share a set module (e.g. shots/_set.py)
shot = next(s for s in timeline.load(ep)["shots"] if s["id"] == a.shot)
sc = lib.reset(samples=a.samples)
spec = importlib.util.spec_from_file_location(a.shot, ep / "shots" / f"{a.shot}.py")
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
lib.dur, lib.h_in = shot["dur"], shot["h_in"]
mod.build(lib)
sc.frame_start, sc.frame_end = 1, lib.f(shot["dur"]) - 1

if a.stills:
    out = ep / "renders" / "stills"; out.mkdir(parents=True, exist_ok=True)
    for t in a.stills.split(","):
        sc.frame_set(lib.f(shot["h_in"] + float(t)))
        sc.render.filepath = str(out / f"{a.shot}_{float(t):.2f}.png")
        t0 = time.time(); bpy.ops.render.render(write_still=True)
        print(f"STILL {sc.render.filepath} {time.time() - t0:.1f}s")
else:
    out = ep / "renders" / a.shot; out.mkdir(parents=True, exist_ok=True)
    for fr in range(sc.frame_start, sc.frame_end + 1):
        p = out / f"{fr:04d}.png"
        if p.exists(): continue
        sc.frame_set(fr); sc.render.filepath = str(p)
        t0 = time.time(); bpy.ops.render.render(write_still=True)
        print(f"FRAME {fr}/{sc.frame_end} {time.time() - t0:.1f}s", flush=True)
