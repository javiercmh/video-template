# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow"]
# ///
"""Subtitles in other languages, with the timing of english.srt: uv run scripts/subtitles.py videos/my-video spanish

First run:  writes upload/subtitles/spanish.txt with one caption per line. Translate it, keep the lines.
Second run: writes upload/subtitles/spanish.srt from it."""
import re, sys
from common import Video, die

if len(sys.argv) != 3 or sys.argv[2] == "english": sys.exit(__doc__)
v = Video(sys.argv[1]); txt = v.srt.with_name(sys.argv[2] + ".txt")
if not v.srt.exists(): die("english.srt not found; run transcribe.py --final first")
cues = [c.split("\n") for c in re.split(r"\n\s*\n", v.srt.read_text(encoding="utf-8").strip())]
if not txt.exists():
    txt.write_text("\n".join(" ".join(c[2:]) for c in cues) + "\n", encoding="utf-8"); sys.exit(f"Now translate {txt}, line by line, and run this again.")
lines = txt.read_text(encoding="utf-8").strip().split("\n")
if len(lines) != len(cues): die(f"{txt.name} has {len(lines)} lines, but there are {len(cues)} captions")


def wrap(s, m=42):
    if len(s) <= m or " " not in s: return s
    w = s.split(); a, b = min(((" ".join(w[:i]), " ".join(w[i:])) for i in range(1, len(w))), key=lambda p: abs(len(p[0]) - len(p[1])) - (6 if p[0][-1] in ",.:?" else 0)); return a + "\n" + b


out = v.srt.with_name(sys.argv[2] + ".srt"); out.write_text("\n".join(f"{c[0]}\n{c[1]}\n{wrap(l.strip())}\n" for c, l in zip(cues, lines)), encoding="utf-8"); print(f"Wrote {out}")
