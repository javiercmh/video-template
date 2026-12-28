# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Checks the finished files: uv run scripts/check.py videos/my-video

Looks for missing or doubled frames, different lengths of sound and picture, wrong loudness and bad captions,
and writes build/sheet-*.jpg with one picture every few seconds. Look at them for private things on the screen."""
import re, subprocess as sp, sys
from common import *

if len(sys.argv) != 2: sys.exit(__doc__)
v = Video(sys.argv[1]); bad = 0


def report(ok, msg):
    global bad; bad += not ok; print(("ok    " if ok else "CHECK ") + msg)


def probe(f, stream, what):
    return sp.run(["ffprobe", "-v", "error", "-select_streams", stream, "-show_entries", what, "-of", "csv=p=0", str(f)], capture_output=True, text=True, check=True).stdout


files = [f for f in (v.tutorial, v.upload / "short.mp4") if f.exists()]
if not files: die("nothing in upload/ yet")
for f in files:
    print(f.name); a, b = (float(probe(f, s, "stream=duration").strip().strip(",")) for s in ("v:0", "a:0")); report(abs(a - b) < .06, f"length: picture {a:.2f} s, sound {b:.2f} s")
    num, den = map(int, probe(f, "v:0", "stream=r_frame_rate").strip().strip(",").split("/")); step = den / num
    t = sorted(float(x.strip(",")) for x in probe(f, "v:0", "packet=pts_time").split()); gaps = [p for p, q in zip(t, t[1:]) if not .5 * step < q - p < 1.5 * step]
    report(not gaps, f"frames: {len(t)}" + (f", irregular at {', '.join(f'{g:.2f}' for g in gaps[:5])} s" if gaps else ", evenly spaced"))
    log = sp.run(["ffmpeg", "-hide_banner", "-i", str(f), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    level, peak = float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", log)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)[-1])
    report(-16 < level < -12.5 and peak < -.9, f"loudness: {level} LUFS (aim for -14), peak {peak} dBFS")
    tall = f.name == "short.mp4"; every = max(1, a / 60); w = 200 if tall else 384
    run("-i", f, "-vf", f"fps=1/{every:.3f},scale={w}:-2,tile={'10x6' if tall else '6x10'}", "-frames:v", "1", "-update", "1", v.build / f"sheet-{f.stem}.jpg"); print(f"      pictures: {v.build / f'sheet-{f.stem}.jpg'}")
sec = lambda s: sum(float(x) * k for x, k in zip(s.replace(",", ".").split(":"), (3600, 60, 1)))
for f in sorted((v.upload / "subtitles").glob("*.srt")):
    last, odd = 0, []
    for i, c in enumerate(re.split(r"\n\s*\n", f.read_text(encoding="utf-8").strip()), 1):
        l = c.split("\n"); s, e = map(sec, l[1].split(" --> ")); s_ = " ".join(l[2:])
        if s < last - .001 or e <= s: odd.append(f"{i} (time)")
        elif len(s_) / (e - s) > 25: odd.append(f"{i} (too fast)")
        elif len(l) > 4 or max(map(len, l[2:] or [""])) > 46: odd.append(f"{i} (too long)")
        last = e
    report(not odd, f"{f.name}: {i} captions" + (f"; look at {', '.join(odd[:8])}" if odd else ""))
print("\nThis can't judge how it sounds: listen to it once, all the way through."); sys.exit(bool(bad))
