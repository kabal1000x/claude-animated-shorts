"""Measure a reference short frame by frame so the style can be copied from numbers, not impressions.

Usage: python _tools/measure.py <video> [--out DIR] [--no-audio]
  reference:  python _tools/measure.py _shared/references/<slug>/source.mp4
  our cut:    python _tools/measure.py episodes/<slug>/out/cut.mp4 --out episodes/<slug>/out/check --no-audio

Writes into DIR (default: the video's folder):
  frames.csv      one row per frame: luma mean/std, dark/bright ratio, saturation, hue, warmth,
                  global motion (pan/tilt/zoom/roll from optical flow), frame difference
  shots.json      cut list + per-shot camera move, pace, look and dominant colours
  words.json      word-level transcript (faster-whisper small.en)
  audio.json      loudness envelope (50 ms), onsets (SFX hits), voice-free gaps
  sheet_NN.jpg    contact sheets of EVERY 3rd frame (10 fps), frame number + time burnt in
"""
import argparse, csv, json, subprocess
from pathlib import Path

import cv2
import numpy as np

CUT_DIFF = 0.28      # mean abs frame difference (0-1) that marks a hard cut
SHEET_STEP = 3       # every 3rd frame on the sheets = 10 fps at 29.97
SHEET_COLS, SHEET_ROWS, THUMB_W = 10, 6, 216


def frame_metrics(prev_g, g, bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    lum = g.astype(np.float32) / 255
    s = hsv[..., 1].astype(np.float32) / 255
    sat_mask = s > 0.25
    hue = float(np.median(hsv[..., 0][sat_mask]) * 2) if sat_mask.mean() > 0.02 else -1
    b, gg, r = [bgr[..., k].astype(np.float32).mean() for k in range(3)]
    m = {"luma": lum.mean(), "contrast": lum.std(), "dark": (lum < 0.08).mean(), "bright": (lum > 0.9).mean(),
         "sat": s.mean(), "hue": hue, "warmth": (r - b) / 255}
    m["diff"] = 0.0 if prev_g is None else float(np.abs(g.astype(np.int16) - prev_g).mean() / 255)
    m.update(dict.fromkeys(("pan", "tilt", "zoom", "roll"), 0.0))
    if prev_g is not None and m["diff"] < CUT_DIFF:
        fl = cv2.calcOpticalFlowFarneback(prev_g, g, None, .5, 3, 15, 3, 5, 1.2, 0)
        tex = np.hypot(cv2.Sobel(prev_g, cv2.CV_32F, 1, 0), cv2.Sobel(prev_g, cv2.CV_32F, 0, 1)) > 30
        if tex.sum() > 150:
            H, W = g.shape
            yy, xx = np.mgrid[0:H, 0:W]
            xc, yc = (xx - W / 2)[tex], (yy - H / 2)[tex]
            u, v = fl[..., 0][tex], fl[..., 1][tex]
            r2 = xc ** 2 + yc ** 2 + 1e-6
            m.update(pan=float(np.median(u)) / W, tilt=float(np.median(v)) / H,
                     zoom=float(np.median((u * xc + v * yc) / r2)), roll=float(np.median((v * xc - u * yc) / r2)))
    return m


def dominant(frames, k=5):
    px = np.concatenate([f.reshape(-1, 3) for f in frames]).astype(np.float32)
    px = px[:: max(1, len(px) // 6000)]
    _, lab, cen = cv2.kmeans(px, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 2,
                             cv2.KMEANS_PP_CENTERS)
    cnt = np.bincount(lab.ravel(), minlength=k)
    return [{"hex": "#%02X%02X%02X" % tuple(int(c) for c in cen[i][::-1]), "share": round(cnt[i] / cnt.sum(), 2)}
            for i in np.argsort(-cnt)]


def classify(mv):
    kinds = []
    if abs(mv["zoom"]) > 0.004: kinds.append("push_in" if mv["zoom"] > 0 else "pull_out")
    if abs(mv["pan"]) > 0.006: kinds.append("truck_left" if mv["pan"] > 0 else "truck_right")
    if abs(mv["tilt"]) > 0.006: kinds.append("pedestal_up" if mv["tilt"] > 0 else "pedestal_down")
    if abs(mv["roll"]) > 0.006: kinds.append("roll_or_orbit")
    return kinds or ["static"]


def analyze_video(src, folder):
    src = str(src)
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS)
    rows, thumbs, small_frames, prev_g, i = [], [], [], None, 0
    while True:
        ok, f = cap.read()
        if not ok: break
        sm = cv2.resize(f, (270, 480), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY)
        m = frame_metrics(prev_g, g, sm)
        rows.append({"frame": i, "t": round(i / fps, 3), **{k: round(v, 4) for k, v in m.items()}})
        small_frames.append(sm[::4, ::4])
        if i % SHEET_STEP == 0:
            th = cv2.resize(f, (THUMB_W, THUMB_W * 16 // 9), interpolation=cv2.INTER_AREA)
            cv2.putText(th, f"{i} {i / fps:.2f}s", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, .45, (0, 0, 0), 3)
            cv2.putText(th, f"{i} {i / fps:.2f}s", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, .45, (255, 255, 255), 1)
            thumbs.append(th)
        prev_g, i = g, i + 1
    cap.release()

    with open(folder / "frames.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    per = SHEET_COLS * SHEET_ROWS
    for n in range(0, len(thumbs), per):
        chunk = thumbs[n:n + per]
        chunk += [np.zeros_like(thumbs[0])] * (per - len(chunk))
        grid = np.vstack([np.hstack(chunk[r * SHEET_COLS:(r + 1) * SHEET_COLS]) for r in range(SHEET_ROWS)])
        cv2.imwrite(str(folder / f"sheet_{n // per + 1:02d}.jpg"), grid, [cv2.IMWRITE_JPEG_QUALITY, 82])

    cuts = [0] + [r["frame"] for r in rows if r["diff"] >= CUT_DIFF] + [len(rows)]
    shots = []
    for a, b in zip(cuts, cuts[1:]):
        seg = rows[a + 1:b] or rows[a:b]
        dur = (b - a) / fps
        mv = {k: round(sum(r[k] for r in seg) * fps / max(1, len(seg)), 4) for k in ("pan", "tilt", "zoom", "roll")}
        # per-second rates; peak shows whether the move eases or is constant
        zs = [r["zoom"] for r in seg]
        shots.append({"shot": len(shots) + 1, "start": round(a / fps, 2), "end": round(b / fps, 2), "dur": round(dur, 2),
                      "camera": {**mv, "kind": classify(mv),
                                 "zoom_profile": [round(np.mean(zs[k:k + 6]) * fps, 3) for k in range(0, len(zs), 6)]},
                      "look": {k: round(float(np.mean([r[k] for r in rows[a:b]])), 3)
                               for k in ("luma", "contrast", "dark", "bright", "sat", "warmth")},
                      "colours": dominant(small_frames[a:b])})
    durs = [s["dur"] for s in shots]
    (folder / "shots.json").write_text(json.dumps({
        "fps": fps, "frames": len(rows), "duration": round(len(rows) / fps, 2), "shots": len(shots),
        "mean_shot_s": round(float(np.mean(durs)), 2), "median_shot_s": round(float(np.median(durs)), 2),
        "film_colours": dominant(small_frames[::3], 6), "list": shots}, indent=1))
    return fps


def analyze_audio(src, folder):
    import librosa
    wav = folder / "audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "16000", str(wav)],
                   check=True)
    y, sr = librosa.load(str(wav), sr=16000)
    hop = 800  # 50 ms
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    db = 20 * np.log10(rms + 1e-9)
    onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=False)
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(y, word_timestamps=True)
    words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for s in segs for w in s.words]
    (folder / "words.json").write_text(json.dumps(words, indent=0))
    gaps = [{"s": a["e"], "e": b["s"], "dur": round(b["s"] - a["e"], 2)} for a, b in zip(words, words[1:])
            if b["s"] - a["e"] > 0.15]
    dur = len(y) / sr
    (folder / "audio.json").write_text(json.dumps({
        "duration": round(dur, 2), "words": len(words), "wpm": round(len(words) / dur * 60, 1),
        "transcript": " ".join(w["w"] for w in words), "gaps_over_150ms": gaps,
        "onsets_s": [round(float(t), 2) for t in onsets],
        "loudness_db_50ms": [round(float(d), 1) for d in db]}, indent=0))
    wav.unlink()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--out")
    ap.add_argument("--no-audio", action="store_true"); a = ap.parse_args()
    video = Path(a.video); folder = Path(a.out) if a.out else video.parent
    folder.mkdir(parents=True, exist_ok=True)
    analyze_video(video, folder)
    if not a.no_audio: analyze_audio(video, folder)
    print("done", folder)
