#!/usr/bin/env python3
"""Write index.html from the edit list, shot list and check results."""
import csv, html, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
edl = json.load(open("edit/edl.json"))
summ = json.load(open("edit/build-summary.json"))
rows = list(csv.DictReader(open("edit/shotlist.csv")))
checks = open("checks.txt").read() if os.path.exists("checks.txt") else "run tools/check.py"
e = html.escape

def mmss(s):
    s = float(s); return f"{int(s//60)}:{s%60:04.1f}"

def size(p):
    n = os.path.getsize(p)
    return f"{n/1e6:.1f} MB" if n > 1e6 else f"{max(1, round(n/1e3))} KB"

# timeline buttons
t = 0.0; btns = []
total = summ["trailer_seconds"]
for it in edl["trailer"]:
    ty = it.get("type", "clip"); d = it["dur"]
    if ty == "clip":
        label, note = mmss(it["start"]) , it["note"]
        shown = f"Shot, from {mmss(it['start'])} in the film. {note}"
    elif ty == "card":
        shown = f"Title card: {it['text'].title()} The score from the next shot starts underneath it, so the card never sits in silence."
    else:
        shown = "End card with the credit line. The last shot's music carries on underneath."
    when = f"{mmss(t)} to {mmss(t+d)}  "
    cls = "" if ty == "clip" else ty
    btns.append(f'<button class="{cls}" style="flex:{d} 1 0" data-t="{t:.2f}" data-d="{d}" data-when="{e(when)}" data-note="{e(shown)}" aria-label="{e(when + shown)}"><span>{"" if d < 1.5 else format(d, "g") + "s"}</span></button>')
    t += d

trs = []
for r in rows:
    if r["type"] == "clip":
        trs.append(f'<tr><td class="m">{r["#"]}</td><td class="m">{r["timeline_in"][3:-2]}</td><td class="m">{r["source_in"][3:-2]}</td><td class="m">{float(r["seconds"]):.1f} s</td><td>{e(r["note"])}</td></tr>')
    else:
        trs.append(f'<tr class="cardrow"><td class="m"></td><td class="m">{r["timeline_in"][3:-2]}</td><td class="m"></td><td class="m">{float(r["seconds"]):.1f} s</td><td>{e(r["note"] if r["type"]=="card" else "End card with the credit line")}</td></tr>')

chk = []
for line in checks.splitlines():
    if line.startswith("PASS"): chk.append(f'<span class="p">PASS</span>{e(line[4:])}')
    elif line.startswith("FAIL"): chk.append(f'<span class="f">FAIL</span>{e(line[4:])}')
    else: chk.append(e(line))

files = [
    ("media/trailer.mp4", "Trailer cut, 16:9 widescreen", "1280 x 544, H.264 and AAC, -16 LUFS"),
    ("media/vertical.mp4", "Vertical cut for social, 9:16", "1080 x 1920, burned-in captions, -16 LUFS"),
    ("media/trailer.srt", "Captions (SRT)", "For the upload; drawn from the film's own subtitles"),
    ("media/trailer.vtt", "Captions (VTT)", "What the player above uses"),
    ("edit/trailer.edl", "Edit decision list", "CMX 3600, opens in Resolve and Premiere"),
    ("edit/shotlist.csv", "Shot list", "In and out points with a note on every shot"),
    ("tools/build.py", "The build script", "Rebuilds both cuts from the edit list"),
    ("tools/check.py", "The checks", "Run against the finished files"),
]
frow = "".join(f'<li><div><a href="{p}">{e(n)}</a><small>{e(s)}</small></div><span class="sz">{size(p)}</span></li>' for p, n, s in files)

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sintel, cut two ways: a trailer and a vertical social edit | Alex Mercer Projects</title>
<meta name="description" content="A concept demo video edit: a 53 second trailer cut and a 29 second vertical social cut made from the open Sintel footage, with captions, an edit list, a shot list and a loudness-checked mix.">
<link rel="stylesheet" href="assets/css/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap">
 <a class="brand" href="https://alexmercerprojects.com/">Alex Mercer <span>Projects</span></a>
 <nav aria-label="Page"><a href="#cuts">The cuts</a><a href="#timeline">Timeline</a><a href="#reframe">Reframing</a><a href="#files">Files</a><a href="#checks">Checks</a></nav>
</div></header>
<main id="main">
<div class="hero"><div class="wrap">
 <p class="kicker">Video editing sample</p>
 <h1>One film, cut <em>two ways</em>: a trailer and a vertical social edit.</h1>
 <p class="lede">Editors get asked for the same story at different lengths and shapes. This is a {summ["trailer_seconds"]:.0f} second widescreen trailer and a {summ["vertical_seconds"]:.0f} second vertical cut, built from one open-licensed short film, with captions, an edit list, a shot list and a mix that was measured, not guessed.</p>
 <p class="badge"><i></i>Concept demo. Not a client project, and not an official trailer.</p>
 <div class="stage" id="cuts">
  <div>
   <div class="frame"><video id="trailer" controls preload="metadata" playsinline poster="assets/img/trailer-poster.jpg">
    <source src="media/trailer.mp4" type="video/mp4"><track kind="captions" src="media/trailer.vtt" srclang="en" label="English" default>
    Your browser can't play this video. <a href="media/trailer.mp4">Download the trailer cut</a>.</video></div>
   <p class="cap">Trailer cut, 16:9, {summ["trailer_seconds"]:.0f} s. Click any block in the timeline below to jump to that shot.</p>
  </div>
  <div>
   <div class="frame tall"><video controls preload="metadata" playsinline poster="assets/img/vertical-poster.jpg"><source src="media/vertical.mp4" type="video/mp4">
    <a href="media/vertical.mp4">Download the vertical cut</a>.</video></div>
   <p class="cap">Vertical cut, 9:16, {summ["vertical_seconds"]:.0f} s. Sound on.</p>
  </div>
 </div>
</div></div>

<section id="what"><div class="wrap">
 <p class="kicker">What this shows</p>
 <h2>The decisions behind the cut</h2>
 <p class="intro">Anyone can drop clips on a timeline. The work is in what stays, where the cut lands, what the viewer hears under it and how the same story survives a change of shape.</p>
 <div class="grid3">
  <div class="card"><p class="n">01 / Pace and structure</p><h3>Four acts in under a minute</h3><p>A hunter, a friend, a loss, and what comes after. Quiet opens, warm middle, a hard turn, then room for the last image to breathe before the title.</p></div>
  <div class="card"><p class="n">02 / Sound</p><h3>The score does the stitching</h3><p>Each title card borrows the music from the shot that follows it, so the cut into picture feels earned. Dialogue lands on the cut, and a script refuses to build if a card would drag half a line of someone's speech under it.</p></div>
  <div class="card"><p class="n">03 / Reframing</p><h3>Widescreen to phone, shot by shot</h3><p>The film is 2.39:1. A phone wants 9:16. Each shot gets its own square crop, aimed at the subject, over a soft blurred backdrop, with a headline above and captions below.</p></div>
  <div class="card"><p class="n">04 / Captions</p><h3>Two kinds, done properly</h3><p>Burned-in for the vertical cut, where sound is often off, and a separate caption file for the trailer. The trailer's file is retimed from the film's subtitles to the new timeline and checked for line length and reading speed.</p></div>
  <div class="card"><p class="n">05 / Mix</p><h3>Measured to -16 LUFS</h3><p>Both cuts are loudness-matched in two passes, with peaks held under -1 dBFS, so the video sits right next to other videos in a feed instead of jumping out or disappearing.</p></div>
  <div class="card"><p class="n">06 / Handover</p><h3>An edit anyone can pick up</h3><p>A standard edit list and a shot list with a note on every decision, so another editor, or you, can open the cut in Resolve or Premiere and change it.</p></div>
 </div>
</div></section>

<section id="timeline"><div class="wrap">
 <p class="kicker">The trailer, shot by shot</p>
 <h2>Timeline</h2>
 <p class="intro">Each block is one shot, sized to its length. Dashed blocks are title cards. Click one to play from there, or hover to read why it is there.</p>
 <div class="tl" role="group" aria-label="Trailer timeline">{"".join(btns)}</div>
 <div class="ruler" aria-hidden="true"><span>0:00</span><span>{mmss(total/2)}</span><span>{mmss(total)}</span></div>
 <p class="note" id="tl-note" aria-live="polite"><b>Tip</b>Pick a block to see the note on that shot.</p>
 <div class="tblwrap"><table>
  <thead><tr><th>#</th><th>Trailer</th><th>Film</th><th>Length</th><th>Why it is there</th></tr></thead>
  <tbody>{"".join(trs)}</tbody></table></div>
</div></section>

<section id="reframe"><div class="wrap">
 <p class="kicker">Widescreen to vertical</p>
 <h2>One crop per shot, not one crop for the film</h2>
 <p class="intro">Centre-cropping a 2.39:1 film to a phone cuts faces in half. Each shot here has its own crop, set by eye on the subject. On the left is the source frame with the crop box in gold, on the right is the frame that came out.</p>
 <div class="figs">
  <figure class="fig"><img src="assets/img/reframe-1.webp" width="1218" height="443" loading="lazy" alt="A source frame of a hunter in the snow with a gold crop box over her, next to the vertical frame cut from it"><figcaption>Shot 1: snow, crop sits on the figure and the horizon line.</figcaption></figure>
  <figure class="fig"><img src="assets/img/reframe-2.webp" width="1218" height="443" loading="lazy" alt="A source frame of a young woman on a rooftop with a gold crop box around her, next to the vertical frame"><figcaption>Shot 2: the lead on the left third, so the crop moves left to keep her centred.</figcaption></figure>
  <figure class="fig"><img src="assets/img/reframe-3.webp" width="1218" height="443" loading="lazy" alt="A source frame of a dragon in a cave with a gold crop box, next to the vertical frame with the caption Scales"><figcaption>Shot 3: the dragon, with the line of dialogue burned in below.</figcaption></figure>
  <figure class="fig"><img src="assets/img/reframe-4.webp" width="1218" height="443" loading="lazy" alt="A source frame of a woman lying in a dark cave with a gold crop box over her face and arm, next to the vertical frame"><figcaption>Shot 4: a dark frame where the crop follows her face, not the middle of the picture.</figcaption></figure>
 </div>
</div></section>

<section id="files"><div class="wrap">
 <p class="kicker">Deliverables</p>
 <h2>What you would receive</h2>
 <p class="intro">Finished files and the working files behind them. For a real job, the footage, brief and brand notes would come from you, and the length and shapes would be whatever you publish to.</p>
 <ul class="files">{frow}</ul>
</div></section>

<section id="checks"><div class="wrap">
 <p class="kicker">Proof it holds up</p>
 <h2>Checks on the finished files</h2>
 <p class="intro">A script reads the finished videos, captions and edit list and fails if anything is off. This is its output from the final build.</p>
 <div class="checks" role="region" aria-label="Check results" tabindex="0">{chr(10).join(chk)}</div>
</div></section>

<section id="honest"><div class="wrap">
 <p class="kicker">Straight answers</p>
 <h2>What is mine and what is not</h2>
 <div class="two">
  <div><h3>Made for this demo</h3><ul>
   <li>The choice of shots, their order and where every cut lands</li>
   <li>The title cards, headlines, end cards and their timing</li>
   <li>The sound transitions, the loudness mix and the captions timing</li>
   <li>The shot-by-shot reframing for vertical, with the burned-in captions</li>
   <li>The edit list, shot list, build script and checks</li></ul></div>
  <div><h3>Not mine</h3><ul>
   <li>The film itself: <em>Sintel</em> was made by the Blender Foundation and released under CC BY 3.0. All pictures, voices and music belong to its makers.</li>
   <li>This is a fan-style edit of an open film to show editing, not an official trailer, and it was not made for or with the Blender Foundation.</li>
   <li>The tagline cards are written for this demo, they are not from the film.</li></ul></div>
 </div>
 <p class="intro" style="margin-top:30px">Film: Sintel, (c) copyright Blender Foundation | <a href="https://durian.blender.org/">durian.blender.org</a>, licensed <a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a>. Fonts are open (SIL OFL). More in <a href="CREDITS.md">CREDITS.md</a>.</p>
</div></section>
</main>
<footer><div class="wrap">
 <p>Concept demo by Alex Mercer Projects. No client work is shown on this page and nothing here is a real client's footage.</p>
 <p>Source for everything on this page: <a href="https://github.com/alexmercer-projects/sintel-edit-reel">github.com/alexmercer-projects/sintel-edit-reel</a>.</p>
 <a class="cta" href="mailto:alexmercer.projects@gmail.com?subject=A%20video%20editing%20project">Send footage or a brief</a>
</div></footer>
<script src="assets/js/page.js"></script>
</body>
</html>
'''
open("index.html", "w", encoding="utf-8").write(page)
print("wrote index.html", len(page))
