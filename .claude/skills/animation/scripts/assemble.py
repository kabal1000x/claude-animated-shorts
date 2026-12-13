"""Cut the rendered shots into the episode: transitions, captions, voice (and the sound mix if present).

  python .claude/skills/animation/scripts/assemble.py episodes/<slug> [--out name.mp4] [--no-captions]

Reads shots.json (timeline.py), renders/<shot>/NNNN.png, the voice, and 05_sound/mix.wav when it exists.
Writes episodes/<slug>/out/<name>.mp4 (H.264, 1080x1920, 29.97 fps, AAC).
"""
import argparse, subprocess, sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import timeline

W, H, FPS = 1080, 1920, timeline.FPS
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CAP_SIZE, CAP_STROKE, CAP_Y = 76, 4, 0.78          # _shared/style.md: cap height ~3% H, centre at 78% H


def ease(p):
    return p * p * (3 - 2 * p)


class Shot:
    def __init__(self, ep, s):
        self.s, self.dir = s, ep / "renders" / s["id"]
        self.n = len(list(self.dir.glob("*.png")))
        assert self.n, f"no frames rendered for {s['id']}"

    def at(self, t):
        i = min(self.n, max(1, round((t - self.s["r0"]) * FPS) + 1))
        im = cv2.imread(str(self.dir / f"{i:04d}.png"))
        return im if im.shape[:2] == (H, W) else cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)


def line_blur(im, length, vertical=False):
    k = max(1, int(length)) | 1
    ker = np.zeros((k, k), np.float32)
    (ker.__setitem__((slice(None), k // 2), 1) if vertical else ker.__setitem__((k // 2, slice(None)), 1))
    return cv2.filter2D(im, -1, ker / k)


def zoom(im, s):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
    return cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REFLECT)


def radial(im, s0, s1, n=8):
    return np.mean([zoom(im, s0 + (s1 - s0) * k / (n - 1)).astype(np.float32) for k in range(n)], 0).astype(np.uint8)


def flip(im, ang, far_left=False):
    """Card turned by ang (0..90 deg) about the vertical centre axis, perspective, on black. The outgoing card turns
    its right edge away; the incoming one arrives with its left edge away, so the turn reads as one rotation."""
    c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    hw, d = W / 2 * c, 0.35 * W * s                      # half width on screen, depth shrink of far edge
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    l, r = (d * 0.5, 0) if far_left else (0, d * 0.5)
    dst = np.float32([[W / 2 - hw, l], [W / 2 + hw, r], [W / 2 + hw, H - r], [W / 2 - hw, H - l]])
    return cv2.warpPerspective(im, cv2.getPerspectiveTransform(src, dst), (W, H))


def transition(kind, a, b, p, d=None):
    e = ease(p)
    if kind == "dissolve":
        return cv2.addWeighted(a, 1 - e, b, e, 0)
    if kind == "whip":
        vert = d in ("up", "down"); sign = -1 if d in ("left", "up") else 1
        span = (H if vert else W) * 0.55
        blur = 6 + 160 * np.sin(np.pi * p)
        img, off = (a, sign * e * span) if p < 0.5 else (b, -sign * (1 - e) * span)
        M = np.float32([[1, 0, 0 if vert else off], [0, 1, off if vert else 0]])
        return line_blur(cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT), blur, vert)
    if kind == "push":            # dive into the subject: A rushes in and blows out, B emerges from the glare
        glare = np.sin(np.pi * p) ** 1.5 * 0.85
        img = radial(a, 1 + 1.6 * e, 1 + 2.4 * e) if p < 0.5 else radial(b, 1 + 0.5 * (1 - e), 1 + 0.9 * (1 - e))
        return cv2.addWeighted(img, 1 - glare, np.full_like(img, 245), glare, 0)
    if kind == "flip":
        return flip(a, 90 * min(1, p * 2)) if p < 0.5 else flip(b, 90 * (1 - (p - 0.5) * 2), far_left=True)
    if kind == "defocus":
        r = 1 + 60 * np.sin(np.pi * p)
        img = a if p < 0.5 else b
        return cv2.GaussianBlur(img, (0, 0), r / 3)
    return b if p >= 0.5 else a   # cut


def caption_layer(text):
    font = ImageFont.truetype(FONT, CAP_SIZE)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.text((W / 2, H * CAP_Y), text, font=font, fill="white", anchor="mm",
            stroke_width=CAP_STROKE, stroke_fill="black")
    a = np.array(im).astype(np.float32)
    return a[..., [2, 1, 0]], a[..., 3:] / 255


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ep"); ap.add_argument("--out", default="cut.mp4")
    ap.add_argument("--no-captions", action="store_true"); a = ap.parse_args()
    ep = Path(a.ep).resolve(); spec = timeline.load(ep)
    shots = [Shot(ep, s) for s in spec["shots"]]
    mix = ep / "05_sound" / "mix.wav"
    audio = mix if mix.exists() else ep / spec["audio"]
    (ep / "out").mkdir(exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", "30000/1001", "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", str(ep / "out" / a.out)], stdin=subprocess.PIPE)
    cache = {}
    for n in range(round(spec["duration"] * FPS)):
        t = n / FPS
        i = next(k for k, s in enumerate(spec["shots"]) if t < s["end"] or k == len(shots) - 1)
        s = spec["shots"][i]
        frame = None
        for j in (i, i + 1):      # inside a transition window around the start of shot j?
            if 0 < j < len(shots):
                sj = spec["shots"][j]; d = sj["in"]["dur"]
                if d and abs(t - sj["start"]) < d / 2:
                    p = (t - (sj["start"] - d / 2)) / d
                    frame = transition(sj["in"]["type"], shots[j - 1].at(t), shots[j].at(t), p, sj["in"].get("dir"))
        if frame is None: frame = shots[i].at(t)
        if not a.no_captions:
            ch = next((c for c in spec["chunks"] if c[1] <= t < c[2]), None)
            if ch:
                if ch[0] not in cache: cache[ch[0]] = caption_layer(ch[0])
                rgb, al = cache[ch[0]]
                frame = (frame * (1 - al) + rgb * al).astype(np.uint8)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close(); enc.wait()
    print("wrote", ep / "out" / a.out)


if __name__ == "__main__":
    main()
