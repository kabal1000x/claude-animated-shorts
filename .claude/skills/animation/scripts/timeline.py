"""The episode clock: shots.json + words.json -> render spans and caption chunks. Shared by render.py and assemble.py.

shots.json:
{
  "audio": "02_voice/voice.wav",          # relative to the episode folder
  "words": "02_voice/words.json",         # [{"w","s","e"}], the clock everything is built on
  "shots": [
    {"id": "s01", "end": 1.00, "in": null, "what": "..."},
    {"id": "s02", "end": 3.90, "in": {"type": "push", "dur": 0.23}, "what": "..."}
  ],                                        # a shot starts where the previous one ends; first starts at 0
  "captions": ["They soak", "$1 bills", ...] # optional authored chunks; must concatenate to the transcript
}
Transition types: cut, dissolve, whip (dir: left|right|up|down), push, flip, defocus. A transition is centred on the
boundary, so each shot is rendered with a handle of dur/2 on each side that has one.
"""
import json, re
from pathlib import Path

FPS = 30000 / 1001


def load(ep):
    ep = Path(ep)
    spec = json.loads((ep / "shots.json").read_text())
    words = json.loads((ep / spec["words"]).read_text())
    shots, start = spec["shots"], 0.0
    for i, s in enumerate(shots):
        s["start"] = start; start = s["end"]
        tin = s.get("in") or {"type": "cut", "dur": 0}
        s["in"] = tin
        nxt = shots[i + 1].get("in") if i + 1 < len(shots) else None
        s["h_in"] = tin["dur"] / 2
        s["h_out"] = (nxt or {"dur": 0})["dur"] / 2
        s["r0"] = s["start"] - s["h_in"]            # first rendered instant (episode time)
        s["dur"] = s["end"] + s["h_out"] - s["r0"]  # rendered length (seconds)
    spec["duration"] = shots[-1]["end"]
    spec["chunks"] = chunks(words, spec.get("captions"))
    return spec


def _norm(x):
    return re.sub(r"[^a-z0-9$%]", "", x.lower())


def chunks(words, authored=None):
    """[(text, t_on, t_off)]: each chunk shows from its first word until the next chunk starts."""
    groups = []
    if authored:
        i = 0
        for text in authored:
            n = len(text.split()); groups.append((text, words[i:i + n])); i += n
        assert i == len(words) and all(_norm(t) == _norm("".join(w["w"] for w in g)) for t, g in groups), \
            "captions do not match the transcript word for word"
    else:
        cur = []
        for w in words:
            cur.append(w)
            if len(cur) == 2 or w["w"][-1] in ".,?!;:":
                groups.append((" ".join(x["w"] for x in cur), cur)); cur = []
        if cur: groups.append((" ".join(x["w"] for x in cur), cur))
    out = []
    for k, (text, g) in enumerate(groups):
        off = groups[k + 1][1][0]["s"] if k + 1 < len(groups) else g[-1]["e"] + 0.3
        out.append((text.strip(" .,;:"), g[0]["s"], off))
    return out
