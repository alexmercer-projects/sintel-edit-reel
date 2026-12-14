"""Make static font files from the variable Google Fonts: TTF for video text, WOFF2 for the page."""
import sys, os
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

G = "/usr/share/fonts/truetype/sand-box/google"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts")
os.makedirs(OUT, exist_ok=True)
JOBS = [
    ("Fraunces/Fraunces-VariableFont_SOFT,WONK,opsz,wght.ttf", "Fraunces-Semibold", dict(wght=600, opsz=96, SOFT=0, WONK=0)),
    ("Fraunces/Fraunces-Italic-VariableFont_SOFT,WONK,opsz,wght.ttf", "Fraunces-Italic", dict(wght=400, opsz=96, SOFT=0, WONK=0)),
    ("Hanken Grotesk/HankenGrotesk-VariableFont_wght.ttf", "HankenGrotesk-Regular", dict(wght=400)),
    ("Hanken Grotesk/HankenGrotesk-VariableFont_wght.ttf", "HankenGrotesk-Bold", dict(wght=700)),
]
for src, name, axes in JOBS:
    f = TTFont(os.path.join(G, src))
    inst = instantiateVariableFont(f, axes, inplace=False)
    inst.save(os.path.join(OUT, name + ".ttf"))
    inst.flavor = "woff2"
    inst.save(os.path.join(OUT, name + ".woff2"))
    print("made", name)
