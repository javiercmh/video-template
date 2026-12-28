# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["faster-whisper", "numpy", "pillow"]
# ///
"""Writes what is said, with times: uv run scripts/transcribe.py videos/my-video [--final] [--model small]

Without --final: every clip, to build/transcripts/<clip>.txt, with the time of each word. Use it to find the cuts.
With --final:    upload/tutorial.mp4, to upload/subtitles/english.srt. Read it and correct the names."""
import argparse, subprocess as sp
import numpy as np
from common import Video, die
from faster_whisper import WhisperModel

a = argparse.ArgumentParser(); a.add_argument("folder"); a.add_argument("--final", action="store_true"); a.add_argument("--model", default="small"); a.add_argument("--language", default="en"); a = a.parse_args()
v = Video(a.folder); model = WhisperModel(a.model, device="cpu", compute_type="int8")


def words(path):
    raw = sp.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return [w for s in model.transcribe(np.frombuffer(raw, np.float32), language=a.language, word_timestamps=True)[0] for w in s.words]


def stamp(t):
    ms = round(t * 1000); return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def wrap(s, m=42):
    if len(s) <= m: return s
    w = s.split(); x, y = min(((" ".join(w[:i]), " ".join(w[i:])) for i in range(1, len(w))), key=lambda p: abs(len(p[0]) - len(p[1])))
    return x + "\n" + y


if a.final:
    if not v.tutorial.exists(): die("upload/tutorial.mp4 not found; run cut.py first")
    cues, cur = [], []
    for w in words(v.tutorial):
        s = "".join(x.word for x in cur).strip()
        if cur and (w.start - cur[-1].end > .6 or len(s + w.word) > 76 or s[-1] in ".?!" or (s[-1] in ",:;" and len(s) > 34)): cues.append(cur); cur = []
        cur.append(w)
    if cur: cues.append(cur)
    out = []
    for i, c in enumerate(cues):
        end = max(c[-1].end + .15, c[0].start + .8)
        if i + 1 < len(cues): end = min(end, cues[i + 1][0].start)
        out.append(f"{i + 1}\n{stamp(c[0].start)} --> {stamp(end)}\n{wrap(''.join(x.word for x in c).strip())}\n")
    v.srt.write_text("\n".join(out), encoding="utf-8"); print(f"{len(out)} captions in {v.srt}")
else:
    d = v.build / "transcripts"; d.mkdir(exist_ok=True)
    for name in v.cfg.get("clips", {}):
        lines, cur = [], []
        for w in words(v.clip(name)[0]):
            if cur and (w.start - cur[-1].end > .5 or len(cur) >= 14): lines.append(cur); cur = []
            cur.append(w)
        if cur: lines.append(cur)
        f = d / f"{name}.txt"
        f.write_text("\n\n".join("".join(x.word for x in l).strip() + "\n    " + " ".join(f"{x.start:.2f}:{x.word.strip()}" for x in l) + f" |{l[-1].end:.2f}" for l in lines) + "\n", encoding="utf-8"); print(f)
