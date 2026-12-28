"""The end screen, used by cut.py for a cut with end_screen = true. Settings are in [end_screen]."""
import numpy as np
from PIL import Image, ImageDraw
from common import *


class EndScreen:
    def __init__(self, video, before):
        c = video.cfg.get("end_screen", {}); self.before = before.convert("RGB"); self.items = []; times = c.get("times", [.6, 1.6, 2.4])
        if len(times) != 3: die("[end_screen] times needs three numbers: title, subscribe button, the rest")
        self.t0 = max(0, times[0] - .5); self.click = times[1] + .7

        def item(t, x, y, w, h, draw):
            im = Image.new("RGBA", (w, h)); draw(ImageDraw.Draw(im), im); self.items.append((t, x, y, im))

        item(times[0], 160, 100, 1600, 200, lambda d, im: text(video, d, (800, 100), c.get("title", "Thanks for watching!"), 140, WHITE, 1560))
        left = 330
        if face := c.get("face"):
            fr = Frames(video.clip(face["clip"])[0], face["time"], 1); f = Image.fromarray(fr.next()); fr.close()
            if not video.cam: die("[end_screen] face needs the [webcam] box")
            x, y, w, h = video.cam; s = min(w, h); f = f.crop((x + (w - s) // 2, y, x + (w - s) // 2 + s, y + s)).resize((380, 380), Image.LANCZOS)

            def circle(d, im): d.ellipse((0, 0, 399, 399), fill=WHITE); im.paste(f, (10, 10), mask(380, 380, 190))
            item(times[0], left, 390, 400, 400, circle); left = 850
        else: left = 600

        def button(d, im): d.rounded_rectangle((0, 0, 719, 159), 80, fill=(230, 33, 23)); text(video, d, (360, 80), c.get("button", "Subscribe"), 78, WHITE, 660)
        item(times[1], left, 420, 720, 160, button)
        if more := c.get("more"):
            def chip(d, im): d.rounded_rectangle((0, 0, 719, 111), 56, fill=PALE); text(video, d, (360, 56), more, 46, INK, 660)
            item(times[2], left, 636, 720, 112, chip)
        if url := c.get("url"): item(times[2] + .3, 60, 880, 1300, 90, lambda d, im: text(video, d, (650, 45), url, 50, WHITE, 1260))
        # the lower right corner stays free for YouTube's own video element

    def frame(self, t):
        im = Image.new("RGB", (W, H), NAVY); u = ease((t - self.t0) / .4)
        for start, x, y, it in self.items:
            a = ease((t - start) / .35)
            if a <= 0: continue
            if it.size == (720, 160) and abs(t - self.click) < .14: k = 1 - .07 * (1 - abs(t - self.click) / .14); it = it.resize((round(720 * k), round(160 * k)), Image.LANCZOS); x += (720 - it.width) // 2; y += (160 - it.height) // 2
            im.paste(it, (x, y + round((1 - a) * 40)), it.getchannel("A").point(lambda p: int(p * a)))
        return np.array(Image.blend(self.before, im, u) if u < 1 else im)
