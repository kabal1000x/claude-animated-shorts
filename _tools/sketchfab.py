"""Search and download Sketchfab models. Auth: SKETCHFAB_API_TOKEN if set, else the cloud network proxy injects it.

  python _tools/sketchfab.py search "realistic man rigged" [n=10]
  python _tools/sketchfab.py get <uid> <name>      -> assets/<name>/ (glTF) + a line in assets/CREDITS.md

Downloads are cached: a model already in assets/<name>/ is not fetched again.
"""
import io, json, os, sys, urllib.parse, urllib.request, zipfile
from pathlib import Path

API = "https://api.sketchfab.com/v3"
ROOT = Path(__file__).resolve().parent.parent / "assets"


def call(path, **params):
    url = f"{API}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url)
    if os.environ.get("SKETCHFAB_API_TOKEN"):
        req.add_header("Authorization", "Token " + os.environ["SKETCHFAB_API_TOKEN"])
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def search(q, n=10):
    for m in call("/search", type="models", q=q, downloadable="true", count=n)["results"]:
        lic = (m.get("license") or {}).get("label", "?")
        print(f"{m['uid']} | {m['name'][:48]} | {lic} | faces {m.get('faceCount')} | anim {m.get('animationCount')}"
              f" | likes {m.get('likeCount')}")


def get(uid, name):
    out = ROOT / name
    if out.exists():
        print("cached", out); return
    meta = call(f"/models/{uid}")
    link = call(f"/models/{uid}/download")["gltf"]["url"]
    with urllib.request.urlopen(link, timeout=300) as r:
        zipfile.ZipFile(io.BytesIO(r.read())).extractall(out)
    lic = (meta.get("license") or {}).get("label", "?")
    credit = f"- `{name}`: \"{meta['name']}\" by {meta['user']['displayName']} ({lic}) {meta['viewerUrl']}\n"
    credits = ROOT / "CREDITS.md"
    if not credits.exists():
        credits.write_text("# Asset credits\n\nOne line per downloaded model (CC-BY needs this attribution).\n\n")
    with credits.open("a") as fh:
        fh.write(credit)
    print("saved", out, "|", lic)


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    search(a[0], int(a[1]) if len(a) > 1 else 10) if cmd == "search" else get(*a)
