# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "opencv-python-headless<5"]
# ///
"""Thumbnail from [thumbnail] in video.toml: uv run scripts/thumbnail.py videos/my-video [--faces]

--faces writes build/faces.jpg with webcam pictures and their times, to pick a good one."""
import sys
import cv2, numpy as np
from PIL import Image, ImageDraw
from common import *

args = [a for a in sys.argv[1:] if a != "--faces"]
if len(args) != 1: sys.exit(__doc__)
v = Video(args[0]); c = v.cfg.get("thumbnail", {})


def still(clip, t):
    f = Frames(v.clip(clip)[0], t, 1); im = Image.fromarray(f.next().copy()); f.close(); return im


def face(clip, t):
    if not v.cam: die("a face needs the [webcam] box")
    x, y, w, h = v.cam; return still(clip, t).crop((x, y, x + w, y + h))


if "--faces" in sys.argv:
    if not v.cam: die("--faces needs the [webcam] box")
    det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml"); smile = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_smile.xml"); found = []
    for name in v.cfg.get("clips", {}):
        path, cam = v.clip(name)
        if not cam: continue
        fr = Frames(path, 0, 1); x, y, w, h = v.cam
        for t in range(int(duration(path))):
            im = fr.next()[y:y + h, x:x + w]; g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY); b = det.detectMultiScale(g, 1.1, 5, minSize=(h // 4, h // 4))
            if len(b): a, d, e, k = max(b, key=lambda r: r[2]); cut = g[d:d + k, a:a + e]; s = smile.detectMultiScale(cut[k // 2:], 1.1, 15); found.append((len(s) > 0, cv2.Laplacian(cut, cv2.CV_64F).var(), name, t, Image.fromarray(im.copy())))
        fr.close()
    if not found: die("no faces found")
    found = sorted(found, key=lambda r: r[:2], reverse=True)[:24]; sheet = Image.new("RGB", (6 * 300, 4 * 270), WHITE); d = ImageDraw.Draw(sheet)
    for i, (_, _, name, t, im) in enumerate(found): x, y = i % 6 * 300, i // 6 * 270; im.thumbnail((290, 235)); sheet.paste(im, (x, y)); d.text((x + 4, y + 238), f"{name} {t}", font=v.font(22), fill=INK)
    sheet.save(v.build / "faces.jpg"); sys.exit(print(f"Wrote {v.build / 'faces.jpg'}"))
im = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(im); a, b = c.get("title", "Your title"), c.get("highlight", ""); size = 160
while v.font(size).getlength(f"{a} {b}".strip()) > 1740: size -= 2
f = v.font(size); d.text((85, 160), a, font=f, fill=WHITE, anchor="lm"); d.text((85 + f.getlength(a + " "), 160), b, font=f, fill=YELLOW, anchor="lm")
if s := c.get("screen"):
    p = still(s["clip"], s["time"]); x, y, w = v.crop(s.get("crop", "full")); p = Image.fromarray(zoom(np.array(p), (x, y, w), 1185, 760)); im.paste(p, (735, 320), mask(1185 + 40, 760 + 40, 32).crop((0, 0, 1185, 760)))
if s := c.get("text"): d.rounded_rectangle((78, 342, 678, 660), 40, fill=PALE); text(v, d, (378, 500), s, 60, INK, 520)
if s := c.get("face"): p = face(s["clip"], s["time"]); h = 290; w = round(h * p.width / p.height); d.rounded_rectangle((78, 715, 78 + w + 14, 715 + h + 14), 28, fill=WHITE); im.paste(p.resize((w, h), Image.LANCZOS), (85, 722), mask(w, h, 22))
out = v.upload / "thumbnail.png"; im.save(out, optimize=True); im.resize((246, 138), Image.LANCZOS).save(v.build / "thumbnail-small.png")
print(f"Wrote {out} ({out.stat().st_size // 1024} KB). Can you read build/thumbnail-small.png?")
if out.stat().st_size > 2_000_000: print("CHECK: YouTube takes at most 2 MB")
