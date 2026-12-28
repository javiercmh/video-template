# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "opencv-python-headless<5"]
# ///
"""Cuts the video described in video.toml: uv run scripts/cut.py videos/my-video [--list]

Writes upload/tutorial.mp4. --list only prints when each cut starts, which helps with chapters."""
import argparse, hashlib, json, os, re, subprocess as sp
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from PIL import Image, ImageDraw
from common import *
from endscreen import EndScreen

KEYS = {"clip", "start", "end", "crop", "zoom", "speed", "mute", "label", "picture", "exact", "end_screen", "hold", "note"}


def load(path):
    raw = sp.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(SR), "-af", "highpass=f=80", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def quiet(x, t, reach=.08):
    """The quietest moment close to t, so that no word is cut."""
    c = np.arange(int((t - reach) * SR), int((t + reach) * SR), 240); c = c[(c > 480) & (c < len(x) - 480)]
    if not len(c): return t
    return c[int(np.argmin([np.sqrt(np.mean(x[i - 480:i + 480] ** 2)) + 2e-3 * abs(i / SR - t) / reach for i in c]))] / SR


def plan(v, sound):
    cuts, n = [], 0
    for i, c in enumerate(v.cfg.get("cut", [])):
        where = f"cut {i + 1}"
        if extra := set(c) - KEYS: die(f"{where}: unknown setting {', '.join(sorted(extra))}")
        if any(k not in c for k in ("clip", "start", "end")): die(f"{where}: needs clip, start and end")
        x = sound[c["clip"]]; s, e = c["start"], c["end"]
        if not 0 <= s < e <= len(x) / SR + .1: die(f"{where}: start and end must be inside the clip ({len(x) / SR:.1f} s)")
        if not c.get("exact"): s, e = quiet(x, s), quiet(x, e)
        s = round(s * v.fps) / v.fps; voice = round((e - s) * v.fps / c.get("speed", 1)); hold = round(c.get("hold", 0) * v.fps)
        cuts.append(dict(c, s=s, voice=voice, frames=voice + hold, at=n, i=i)); n += voice + hold
    if not cuts: die("no [[cut]] in video.toml")
    return cuts, n


def audio(v, sound, cuts, total):
    y = np.zeros(total * SR // v.fps, np.float32); fade = np.linspace(0, 1, 480, dtype=np.float32)
    for c in cuts:
        if c.get("mute"): continue
        n = c["voice"] * SR // v.fps; sp_ = c.get("speed", 1); i = int(c["s"] * SR); x = sound[c["clip"]][i:i + round(n * sp_)].copy()
        if sp_ != 1:
            x = np.frombuffer(sp.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={sp_}", "-f", "f32le", "-"], input=x.tobytes(), capture_output=True, check=True).stdout, np.float32)
        x = np.pad(x, (0, max(0, n - len(x))))[:n].copy()
        if n > 960: x[:480] *= fade; x[-480:] *= fade[::-1]
        o = c["at"] * SR // v.fps; y[o:o + n] = x
    raw, out = v.build / "raw.wav", v.build / "audio.wav"
    run("-f", "f32le", "-ar", SR, "-ac", "1", "-i", "-", raw, input=y.tobytes())
    comp = "acompressor=threshold=-22dB:ratio=3:attack=8:release=150:makeup=2"
    log = sp.run(["ffmpeg", "-hide_banner", "-i", str(raw), "-af", comp + ",loudnorm=I=-14:TP=-1.5:print_format=json", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    level = float(json.loads(log[log.rindex("{"):log.rindex("}") + 1])["input_i"]); gain = -14 - level if level > -60 else 0
    run("-i", raw, "-af", f"{comp},volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.8:level=0,aresample={SR}", "-ac", "2", out)
    return out


def label(v, s):
    f = v.font(68); w = int(f.getlength(s)) + 112; m = Image.new("RGBA", (w, 124)); d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, w - 1, 123), 62, fill=BLUE + (255,)); d.text((w // 2, 62), s, font=f, fill=WHITE + (255,), anchor="mm")
    m = np.array(m.resize((w // 2, 62), Image.LANCZOS)).astype(np.float32); return m[..., :3], m[..., 3:] / 255


def picture(v, c, last):
    cv2.setNumThreads(1); path, cam = v.clip(c["clip"]); pic = c.get("picture"); speed = c.get("speed", 1)
    src, src_cam, t0, ps = path, cam, c["s"], speed
    if pic: (src, src_cam), t0, ps = v.clip(pic["clip"]), pic["start"], pic.get("speed", 1)
    cfg = v.cfg.get("end_screen", {}) if c.get("end_screen") else None
    key = json.dumps([c, v.cfg.get("crops"), v.cam, v.fps, last, cfg, v.cfg.get("font"), str(src), os.path.getmtime(src), os.path.getmtime(path)], sort_keys=True, default=str)
    out = v.build / f"cut-{hashlib.md5(key.encode()).hexdigest()[:12]}.mp4"
    if out.exists(): return out
    if cfg is not None:
        first = Frames(src, t0, v.fps); screen = EndScreen(v, Image.fromarray(first.next())); first.close()
        nxt = lambda j: screen.frame(j / v.fps)
        frames = cams = None
    else:
        frames = Frames(src, t0, v.fps, ps) if not (pic and pic.get("still")) else None
        still = None
        if frames is None: one = Frames(src, t0, v.fps); still = one.next().copy(); one.close()
        cams = Frames(path, c["s"], v.fps, speed) if cam and pic else None
    lab = label(v, c["label"]) if c.get("label") else None; part = out.with_suffix(".part.mp4"); enc = writer(part, W, H, v.fps)
    for j in range(c["frames"]):
        if cfg is not None: f = nxt(j)
        else:
            f = frames.next() if frames else still; own = cams.next() if cams else f
            r = rect_at(v, c.get("crop", "full"), c.get("zoom", []), c["s"] + j / v.fps * speed)
            if r == (0, 0, W) and not cams: f = f.copy()
            else:
                f = f.copy()
                if v.cam and src_cam: x, y, w, h = v.cam; f[max(y - 3, 0):y + h + 3, max(x - 3, 0):x + w + 3] = f[max(y - 3, 0):y + h + 3, max(x - 9, 0):max(x - 9, 0) + 1]
                f = zoom(f, r, W, H)
                if cam: x, y, w, h = v.cam; f[y:y + h, x:x + w] = own[y:y + h, x:x + w]
        if lab: h, w = lab[0].shape[:2]; q = f[24:24 + h, W - 30 - w:W - 30]; q[:] = (q * (1 - lab[1]) + lab[0] * lab[1]).astype(np.uint8)
        if last and cfg is None and c["frames"] - j < v.fps / 2: f = (f * ((c["frames"] - j) / (v.fps / 2))).astype(np.uint8)
        enc.stdin.write(f.tobytes())
    enc.stdin.close()
    if enc.wait(): die(f"could not write cut {c['i'] + 1}")
    for r in (frames, cams):
        if r: r.close()
    os.replace(part, out); return out


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("folder"); a.add_argument("--list", action="store_true"); a = a.parse_args(); v = Video(a.folder)
    sound = {k: load(v.clip(k)[0]) for k in {c["clip"] for c in v.cfg.get("cut", []) if "clip" in c}}
    cuts, total = plan(v, sound)
    for c in cuts: t = c["at"] / v.fps; print(f"{int(t // 60)}:{t % 60:05.2f}  {c['clip']} {c['start']}-{c['end']}  {c.get('note', '')}")
    print(f"Length: {total / v.fps:.1f} s")
    if not a.list:
        sound_file = audio(v, sound, cuts, total)
        with ThreadPoolExecutor(max(1, min(6, (os.cpu_count() or 4) // 3))) as ex: files = list(ex.map(lambda c: picture(v, c, c is cuts[-1]), cuts))
        concat(files, sound_file, v.tutorial, v.build); print(f"Wrote {v.tutorial}")
