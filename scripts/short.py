# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "opencv-python-headless<5"]
# ///
"""Vertical clip from the finished tutorial, for Shorts and LinkedIn: uv run scripts/short.py videos/my-video

The parts are listed under [[short]] in video.toml. Captions come from upload/subtitles/english.srt."""
import re, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageDraw
from common import *

FPS, SW, SH = 30, 1080, 1920
PX, PY, PW, PH = 40, 360, 1000, 750      # screen
CW = 500                                 # webcam width; the rest stays free for the buttons of the app


def captions(v):
    if not v.srt.exists(): die("english.srt not found; run transcribe.py --final first")
    sec = lambda s: sum(float(x) * k for x, k in zip(s.replace(",", ".").split(":"), (3600, 60, 1))); out = []
    for c in re.split(r"\n\s*\n", v.srt.read_text(encoding="utf-8").strip()):
        l = c.split("\n"); a, b = map(sec, l[1].split(" --> ")); w = " ".join(l[2:]).split(); rows = [""]
        for x in w:
            if len(rows[-1]) + len(x) > 27 and rows[-1]: rows.append("")
            rows[-1] = (rows[-1] + " " + x).strip()
        n = sum(map(len, rows)); t = a
        for r in rows: d = (b - a) * len(r) / n; out.append((t, t + d, r)); t += d
    return out


def part(v, i, p, caps):
    cv2.setNumThreads(1); n = round((p["end"] - p["start"]) * FPS); vis = Frames(v.tutorial, p.get("picture_start", p["start"]), FPS, p.get("speed", 1))
    cam = Frames(v.tutorial, p["start"], FPS) if v.cam and p.get("webcam", True) else None; crop = p.get("crop", [0, 0, 1440]); zooms = [[t - p["start"], c] for t, c in p.get("zoom", [])]
    m = np.array(mask(PW, PH, 28), np.float32)[..., None] / 255
    if cam: x, y, w, h = v.cam; ch = round(CW * h / w); cx, cy = (SW - CW) // 2, 1330; mc = np.array(mask(CW, ch, 34), np.float32)[..., None] / 255
    out = v.build / f"short-{i}.mp4"; enc = writer(out, SW, SH, FPS, preset="medium"); cache = {}

    def base(s):
        if s not in cache:
            im = Image.new("RGB", (SW, SH), NAVY); d = ImageDraw.Draw(im); text(v, d, (SW // 2, 215), p.get("headline", ""), 84, YELLOW, 1000); text(v, d, (SW // 2, 1215), s, 66, WHITE, 1000)
            if cam: d.rounded_rectangle((cx - 8, cy - 8, cx + CW + 7, cy + ch + 7), 42, fill=WHITE)
            cache[s] = np.array(im)
        return cache[s]
    for j in range(n):
        t = p["start"] + j / FPS; o = base(next((s for a, b, s in caps if a <= t < b), "")).copy(); f = vis.next().copy()
        if v.cam: X, Y, w, h = v.cam; f[max(Y - 3, 0):Y + h + 3, max(X - 3, 0):X + w + 3] = f[max(Y - 3, 0):Y + h + 3, max(X - 9, 0):max(X - 9, 0) + 1]
        q = o[PY:PY + PH, PX:PX + PW]; q[:] = (q * (1 - m) + zoom(f, rect_at(v, crop, zooms, j / FPS), PW, PH) * m).astype(np.uint8)
        if cam: c = cv2.resize(cam.next()[y:y + h, x:x + w], (CW, ch), interpolation=cv2.INTER_CUBIC); q = o[cy:cy + ch, cx:cx + CW]; q[:] = (q * (1 - mc) + c * mc).astype(np.uint8)
        enc.stdin.write(o.tobytes())
    enc.stdin.close(); vis.close(); cam and cam.close()
    if enc.wait(): die(f"could not write part {i + 1}")
    return out, n


if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    v = Video(sys.argv[1]); parts = v.cfg.get("short", [])
    if not parts: die("no [[short]] in video.toml")
    if not v.tutorial.exists(): die("upload/tutorial.mp4 not found; run cut.py first")
    total = duration(v.tutorial)
    for i, p in enumerate(parts):
        if not 0 <= p.get("start", -1) < p.get("end", 0) <= total + .05: die(f"short {i + 1}: start and end must be inside the tutorial ({total:.1f} s)")
    caps = captions(v)
    with ThreadPoolExecutor(4) as ex: done = list(ex.map(lambda x: part(v, *x, caps), enumerate(parts)))
    x = np.frombuffer(sp.run(["ffmpeg", "-v", "error", "-i", str(v.tutorial), "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32); y = []
    for p, (_, n) in zip(parts, done):
        s = int(p["start"] * SR); k = n * SR // FPS; z = np.pad(x[s:s + k], (0, max(0, k - len(x[s:s + k])))).copy(); r = np.linspace(0, 1, 720, dtype=np.float32); z[:720] *= r; z[-720:] *= r[::-1]; y.append(z)
    wav = v.build / "short.wav"; run("-f", "f32le", "-ar", SR, "-ac", "1", "-i", "-", "-ac", "2", wav, input=np.concatenate(y).tobytes())
    out = v.upload / "short.mp4"; concat([f for f, _ in done], wav, out, v.build); print(f"Wrote {out}, {sum(n for _, n in done) / FPS:.1f} s")
