#!/usr/bin/env python3
"""Stills for the page: the reframing figures, posters and the shot strip."""
import json, os, subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
edl = json.load(open("edit/edl.json"))
SRC = edl["source"]["file"]
os.makedirs("assets/img", exist_ok=True); os.makedirs("work/fig", exist_ok=True)
MONO = ImageFont.truetype("assets/fonts/IBMPlexMono-Regular.ttf", 15)

def grab(path, t, out, scale):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", scale, out], check=True)

# reframing figures: source frame with the crop box, next to the frame that came out
t = 0.0; tl = []
for it in edl["vertical"]:
    tl.append((t, it)); t += it["dur"]
pick = [62.2, 184.4, 555.2, 599.0]
for n, s in enumerate(pick, 1):
    at, it = next((a, i) for a, i in tl if i.get("start") == s)
    off = 0.9 + (3.0 if s == 555.2 else 0)   # land on a frame that shows the subject, after the headline has faded in
    grab(SRC, s + off, f"work/fig/src{n}.png", "scale=960:409:flags=lanczos")
    grab("media/vertical.mp4", at + off, f"work/fig/out{n}.png", "scale=230:409:flags=lanczos")
    a = Image.open(f"work/fig/src{n}.png").convert("RGB")
    cx = int(min(max(it["vx"] * 1920 - 409, 0), 1102) / 2); cw = 409
    dim = Image.new("RGB", a.size, (0, 0, 0)); a2 = Image.blend(a, dim, 0.62)
    a2.paste(a.crop((cx, 0, cx + cw, 409)), (cx, 0))
    d = ImageDraw.Draw(a2); d.rectangle((cx, 0, cx + cw - 1, 408), outline=(201, 163, 92), width=3)
    d = ImageDraw.Draw(a2); d.rectangle((cx, 0, cx + cw - 1, 408), outline=(201, 163, 92), width=3)
    o = Image.open(f"work/fig/out{n}.png").convert("RGB")
    canvas = Image.new("RGB", (960 + 28 + 230, 409 + 34), (11, 11, 13))
    canvas.paste(a2, (0, 0)); canvas.paste(o, (988, 0))
    dc = ImageDraw.Draw(canvas)
    dc.text((4, 418), f"source frame 1920 x 818, crop 818 x 818 at x = {cx*2}", font=MONO, fill=(161, 157, 148))
    dc.text((988, 418), "result 9:16", font=MONO, fill=(161, 157, 148))
    canvas.save(f"assets/img/reframe-{n}.webp", quality=84)
    print("figure", n)

# posters
grab("media/trailer.mp4", 9.1, "work/fig/p1.png", "scale=1280:544")
Image.open("work/fig/p1.png").convert("RGB").save("assets/img/trailer-poster.jpg", quality=86)
grab("media/vertical.mp4", 17.2, "work/fig/p2.png", "scale=540:960")
Image.open("work/fig/p2.png").convert("RGB").save("assets/img/vertical-poster.jpg", quality=86)
