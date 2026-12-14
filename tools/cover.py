#!/usr/bin/env python3
"""The 1200 x 900 card image for the portfolio grid, made from frames of the two cuts."""
import os
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
BG, PAPER, GOLD = (11, 11, 13), (243, 236, 224), (201, 163, 92)
im = Image.new("RGB", (1200, 900), BG)
d = ImageDraw.Draw(im)
t = Image.open("assets/img/trailer-poster.jpg").convert("RGB").resize((1100, 467), Image.LANCZOS)
im.paste(t, (50, 50))
d.rectangle((50, 50, 1149, 516), outline=(38, 38, 43), width=2)
p = Image.open("assets/img/vertical-poster.jpg").convert("RGB").resize((300, 533), Image.LANCZOS)
x, y = 800, 330
d.rounded_rectangle((x - 8, y - 8, x + 307, y + 540), radius=26, fill=(27, 27, 32), outline=(58, 58, 66), width=2)
im.paste(p, (x, y))
F = "assets/fonts/"
kick = ImageFont.truetype(F + "IBMPlexMono-Regular.ttf", 20)
big = ImageFont.truetype(F + "Fraunces-Semibold.ttf", 66)
ital = ImageFont.truetype(F + "Fraunces-Italic.ttf", 66)
sub = ImageFont.truetype(F + "HankenGrotesk-Regular.ttf", 26)
d.text((56, 570), "VIDEO EDITING SAMPLE", font=kick, fill=GOLD)
d.text((54, 612), "Sintel, cut", font=big, fill=PAPER)
w = d.textlength("Sintel, cut ", font=big)
d.text((54 + w, 612), "two ways", font=ital, fill=GOLD)
d.text((54, 700), "A trailer and a vertical social edit", font=sub, fill=(217, 210, 196))
d.text((54, 736), "with captions, an edit list and a checked mix.", font=sub, fill=(217, 210, 196))
d.text((56, 826), "CONCEPT DEMO  |  FILM (c) BLENDER FOUNDATION, CC BY 3.0", font=ImageFont.truetype(F + "IBMPlexMono-Regular.ttf", 15), fill=(161, 157, 148))
im.save("assets/img/cover.webp", quality=84, method=6)
print(os.path.getsize("assets/img/cover.webp"))
