"""Shared helpers: settings, paths, ffmpeg and text drawing."""
import os, shutil, subprocess as sp, sys, tomllib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, SR = 1920, 1080, 48000
NAVY, YELLOW, WHITE, INK, PALE, BLUE = (18, 56, 111), (255, 210, 74), (255, 255, 255), (29, 53, 87), (230, 238, 251), (30, 86, 160)
FONTS = ["/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
ENCODE = ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def die(msg):
    sys.exit("Error: " + msg)


class Video:
    """One video folder with its video.toml."""
    def __init__(self, folder):
        self.dir = Path(folder).resolve()
        cfg = self.dir / "video.toml"
        if not cfg.exists(): die(f"{cfg} not found. Create a video with scripts/new.py")
        for tool in ("ffmpeg", "ffprobe"):
            if not shutil.which(tool): die(f"{tool} is not installed")
        self.cfg = tomllib.loads(cfg.read_text(encoding="utf-8"))
        self.fps = self.cfg.get("fps", 60)
        self.build = self.dir / "build"; self.build.mkdir(exist_ok=True)
        self.upload = self.dir / "upload"; (self.upload / "subtitles").mkdir(parents=True, exist_ok=True)
        self.tutorial = self.upload / "tutorial.mp4"
        self.srt = self.upload / "subtitles" / "english.srt"
        cam = self.cfg.get("webcam"); self.cam = tuple(cam[k] for k in ("x", "y", "width", "height")) if cam else None

    def clip(self, name):
        c = self.cfg.get("clips", {}).get(name)
        if c is None: die(f"clip '{name}' is not listed under [clips]")
        c = {"file": c} if isinstance(c, str) else c
        path = self.dir / c["file"]
        if not path.exists(): die(f"{path} not found")
        return path, bool(self.cam) and c.get("webcam", True)

    def crop(self, name):
        if isinstance(name, list): return tuple(name)
        crops = {"full": [0, 0, W], **self.cfg.get("crops", {})}
        if name not in crops: die(f"crop '{name}' is not listed under [crops]")
        return tuple(crops[name])

    def font(self, size):
        for f in [self.cfg.get("font", "")] + FONTS:
            if f and os.path.exists(f): return ImageFont.truetype(f, size)
        die("no font found. Set font = \"/path/to/a/bold.ttf\" in video.toml")


def run(*args, **kw):
    return sp.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True, **kw)


def duration(path):
    return float(sp.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout)


def ease(u):
    u = min(max(u, 0), 1); return u * u * (3 - 2 * u)


def text(video, d, xy, s, size, fill, width=10 ** 9, anchor="mm"):
    """Draws text, made smaller if it is wider than `width`."""
    while size > 12 and max(d.textlength(l, font=video.font(size)) for l in s.split("\n")) > width: size -= 2
    d.multiline_text(xy, s, font=video.font(size), fill=fill, anchor=anchor, align="center" if anchor[0] == "m" else "left", spacing=size // 6)


def mask(w, h, r):
    m = Image.new("L", (w * 3, h * 3)); ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 3 - 1, h * 3 - 1), r * 3, fill=255)
    return m.resize((w, h), Image.LANCZOS)


class Frames:
    """Reads the frames of a clip from time `t`; the last frame is repeated at the end."""
    def __init__(self, path, t, fps, speed=1):
        import numpy as np
        self.np, self.last = np, None
        self.p = sp.Popen(["ffmpeg", "-v", "error", "-threads", "2", "-ss", f"{max(t, 0):.4f}", "-i", str(path), "-an", "-vf",
                           f"setpts=(PTS-STARTPTS)/{speed},fps={fps},scale={W}:{H}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], stdout=sp.PIPE, bufsize=W * H * 3)

    def next(self):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: self.last = self.np.frombuffer(b, self.np.uint8).reshape(H, W, 3)
        if self.last is None: die("no picture at this time; is it after the end of the clip?")
        return self.last

    def close(self):
        self.p.kill(); self.p.stdout.close(); self.p.wait()


def writer(path, w, h, fps, crf=17, preset="veryfast"):
    return sp.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf",
                     "scale=out_color_matrix=bt709:out_range=tv", *ENCODE, "-preset", preset, "-crf", str(crf), "-threads", "3", "-g", str(fps * 2), str(path)], stdin=sp.PIPE)


def zoom(frame, rect, w, h):
    """Cuts out rect = (x, y, width) and scales it to w x h."""
    import cv2, numpy as np
    x, y, rw = rect; z = w / rw
    if z == 1 and not x and not y and frame.shape[:2] == (h, w): return frame.copy()
    return cv2.warpAffine(frame, np.float64([[z, 0, -x * z], [0, z, -y * z]]), (w, h), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def rect_at(video, crop, zooms, t):
    """Crop at time t; zooms = [[time, crop], ...] each take 0.7 seconds."""
    r = video.crop(crop)
    for zt, c in zooms:
        u = ease((t - zt) / .7); r = tuple(a + (b - a) * u for a, b in zip(r, video.crop(c)))
    return r


def concat(files, audio, out, build):
    lst = build / "join.txt"; lst.write_text("".join(f"file '{f}'\n" for f in files))
    run("-f", "concat", "-safe", "0", "-i", lst, "-i", audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
