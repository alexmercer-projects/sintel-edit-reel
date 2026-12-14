#!/usr/bin/env python3
"""Build the trailer cut and the vertical social cut from the edit decision list (edit/edl.json).

    python3 tools/build.py            # needs src/sintel1080.mkv (see README) and ffmpeg 6+

Writes media/*, edit/trailer.edl, edit/shotlist.csv and captions. Nothing here is random:
the same EDL and the same source file give the same cut.
"""
import csv, json, math, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
WORK = "work"
os.makedirs(WORK, exist_ok=True); os.makedirs("media", exist_ok=True)
FONT_DISPLAY = os.path.abspath("assets/fonts/Fraunces-Semibold.ttf")
FONT_ITALIC = os.path.abspath("assets/fonts/Fraunces-Italic.ttf")
FONT_BOLD = os.path.abspath("assets/fonts/HankenGrotesk-Bold.ttf")
FONT_BODY = os.path.abspath("assets/fonts/HankenGrotesk-Regular.ttf")
FONT_MONO = os.path.abspath("assets/fonts/IBMPlexMono-Regular.ttf")
edl = json.load(open("edit/edl.json"))
SRC = edl["source"]["file"]
FPS = edl["source"]["fps"]
# 5.1 to stereo with the centre channel (dialogue) kept up front
PAN = "pan=stereo|FL=0.9*FC+0.7*FL+0.5*SL+0.3*LFE|FR=0.9*FC+0.7*FR+0.5*SR+0.3*LFE"
GRADE = "eq=contrast=1.05:saturation=1.08:gamma=0.98"


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.stderr.write(r.stderr[-3000:]); raise SystemExit("ffmpeg failed")
    return r


# ---- captions from the film's own English subtitle stream -------------------------------------
def srt_time(s):
    h, m, rest = s.split(":"); sec, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000

def fmt(t, sep=","):
    t = max(0, t); ms = round(t * 1000)
    return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d}{sep}{ms%1000:03d}"

def load_cues():
    p = f"{WORK}/eng.srt"
    if not os.path.exists(p):
        run(["ffmpeg", "-nostdin", "-v", "error", "-i", SRC, "-map", "0:s:m:language:eng", "-y", p])
    cues = []
    for blk in open(p, encoding="utf-8").read().strip().split("\n\n"):
        lines = blk.split("\n")
        a, b = lines[1].split(" --> ")
        cues.append((srt_time(a), srt_time(b), "\n".join(lines[2:])))
    return cues

CUES = load_cues()


# ---- timeline ------------------------------------------------------------------------------------
def layout(items):
    t = 0.0; out = []
    for i, it in enumerate(items):
        it = dict(it); it["dur"] = round(it["dur"] * FPS) / FPS   # whole frames, so picture and sound end together
        it["tl"] = round(t, 4); out.append(it); t += it["dur"]
    return out, t

def retime_cues(tl):
    """Map source cues onto the timeline, trimmed to the clip window that is actually used."""
    out = []
    for it in tl:
        if it.get("type", "clip") != "clip":
            continue
        a, b = it["start"], it["start"] + it["dur"]
        for ca, cb, text in CUES:
            lo, hi = max(a, ca), min(b, cb)
            if hi - lo >= 0.3:
                out.append((it["tl"] + lo - a, it["tl"] + hi - a, text))
    return out

def audio_window(tl, i):
    """Source window for the audio of item i (cards borrow lead-in from the next shot, the title borrows the tail of the last)."""
    it = tl[i]; ty = it.get("type", "clip")
    if ty == "clip":
        return it["start"], it["dur"]
    if ty == "card":
        nxt = tl[i + 1]
        return nxt["start"] - it["dur"], it["dur"]
    prev = tl[i - 1]
    return prev["start"] + prev["dur"], it["dur"]

def check_windows(tl):
    # a card's borrowed audio must not contain someone else's line half-way through
    for i, it in enumerate(tl):
        if it.get("type") in ("card", "title"):
            s, d = audio_window(tl, i)
            for ca, cb, text in CUES:
                if ca < s + d and cb > s:
                    raise SystemExit(f"audio under card at {it['tl']}s overlaps the line {text!r}")


def txt(name, s):
    p = f"{WORK}/txt/{name}.txt"; os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(s); return os.path.abspath(p)

def fade_alpha(d, fi=0.4, fo=0.4):
    return f"'if(lt(t,{fi}),t/{fi},if(gt(t,{d-fo}),max(0,({d}-t)/{fo}),1))'"


# ---- trailer ---------------------------------------------------------------------------------------
W, H = 1280, 544

def build_trailer():
    tl, total = layout(edl["trailer"]); check_windows(tl)
    inputs, fc, vs, as_ = [], [], [], []
    for i, it in enumerate(tl):
        ty = it.get("type", "clip"); d = it["dur"]
        s, ad = audio_window(tl, i)
        prev_card = i > 0 and tl[i - 1].get("type") == "card"
        next_card = i + 1 < len(tl) and tl[i + 1].get("type") in ("card", "title")
        inputs += ["-ss", f"{s:.3f}", "-t", f"{d:.3f}", "-i", SRC]
        a = f"[{i}:a:0]{PAN},aresample=48000,atrim=end_sample={round(d*48000)},asetpts=PTS-STARTPTS"
        if ty == "clip":
            v = f"[{i}:v:0]scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},trim=end_frame={round(d*FPS)},{GRADE},setpts=PTS-STARTPTS"
            if prev_card: v += ",fade=t=in:st=0:d=0.35"
            if next_card: v += f",fade=t=out:st={d-0.45:.2f}:d=0.45"
            a += f",afade=t=in:d={0.35 if prev_card else 0.04},afade=t=out:st={d-(0.45 if next_card else 0.04):.3f}:d={0.45 if next_card else 0.04}"
        elif ty == "card":
            v = (f"color=c=0x0b0b0d:s={W}x{H}:r={FPS}:d={d},format=yuv420p,"
                 f"drawtext=fontfile={FONT_DISPLAY}:textfile={txt(f'card{i}', it['text'])}:fontsize=58:fontcolor=0xf3ece0:"
                 f"x=(w-text_w)/2:y=(h-text_h)/2-10:alpha={fade_alpha(d, 0.6, 0.5)},"
                 f"drawbox=x=(iw-64)/2:y=ih/2+44:w=64:h=2:color=0xc9a35c@1:t=fill")
            a += f",afade=t=in:d=0.9,afade=t=out:st={d-0.15:.3f}:d=0.15"
        else:  # title card
            v = (f"color=c=0x0b0b0d:s={W}x{H}:r={FPS}:d={d},format=yuv420p,"
                 f"drawtext=fontfile={FONT_DISPLAY}:text='SINTEL':fontsize=132:fontcolor=0xf3ece0:x=(w-text_w)/2:y=h/2-120:alpha={fade_alpha(d, 0.9, 0.9)},"
                 f"drawbox=x=(iw-64)/2:y=ih/2+22:w=64:h=2:color=0xc9a35c@1:t=fill,"
                 f"drawtext=fontfile={FONT_BOLD}:text='TRAILER CUT BY ALEX MERCER PROJECTS':fontsize=19:fontcolor=0xc9a35c:x=(w-text_w)/2:y=h/2+50:alpha={fade_alpha(d, 1.2, 0.9)},"
                 f"drawtext=fontfile={FONT_BODY}:text='A concept demo edit. Not a client project, and not an official trailer.':fontsize=20:fontcolor=0xf3ece0@0.8:x=(w-text_w)/2:y=h/2+88:alpha={fade_alpha(d, 1.4, 0.9)},"
                 f"drawtext=fontfile={FONT_BODY}:text='Film (c) copyright Blender Foundation | durian.blender.org | CC BY 3.0':fontsize=17:fontcolor=0xf3ece0@0.55:x=(w-text_w)/2:y=h-62:alpha={fade_alpha(d, 1.6, 0.9)}")
            a += f",afade=t=in:d=0.3,afade=t=out:st={d-2.0:.3f}:d=2.0"
        fc.append(f"{v}[v{i}]" if ty != "clip" else f"{v}[v{i}]")
        fc.append(f"{a}[a{i}]")
        vs.append(f"[v{i}]"); as_.append(f"[a{i}]")
    n = len(tl)
    fc.append("".join(f"{vs[i]}{as_[i]}" for i in range(n)) + f"concat=n={n}:v=1:a=1[vout][aout]")
    script = f"{WORK}/trailer.filter"; open(script, "w").write(";\n".join(fc))
    pre = f"{WORK}/trailer_pre.mkv"
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-/filter_complex", script, "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-crf", "23", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", pre])
    master(pre, "media/trailer.mp4")
    cues = retime_cues(tl)
    write_captions(cues, "media/trailer")
    write_edl(tl); write_shotlist(tl)
    return tl, total, cues


# ---- vertical cut ------------------------------------------------------------------------------------
VW, VH = 1080, 1920
FG = 1080  # square punch-in
FG_Y = 400

def build_vertical():
    tl, total = layout(edl["vertical"])
    # title card borrows the tail of the last shot
    inputs, fc = [], []
    cues = retime_cues([dict(it, type="clip") if it.get("type") != "title" else it for it in tl if it.get("type") != "title"])
    for i, it in enumerate(tl):
        ty = it.get("type", "clip"); d = it["dur"]
        if ty == "clip":
            s = it["start"]
        else:
            s = tl[i - 1]["start"] + tl[i - 1]["dur"]
        inputs += ["-ss", f"{s:.3f}", "-t", f"{d:.3f}", "-i", SRC]
        a = f"[{i}:a:0]{PAN},aresample=48000,atrim=end_sample={round(d*48000)},asetpts=PTS-STARTPTS"
        if ty == "clip":
            x = int(min(max(it["vx"] * 1920 - 409, 0), 1920 - 818))
            nxt_title = i + 1 < len(tl) and tl[i + 1].get("type") == "title"
            v = (f"[{i}:v:0]scale=1920:818:flags=lanczos,setsar=1,fps={FPS},trim=end_frame={round(d*FPS)},{GRADE},setpts=PTS-STARTPTS,split[s{i}a][s{i}b];"
                 f"[s{i}a]crop=460:818:{int(min(max(it['vx']*1920-230,0),1920-460))}:0,scale={VW}:{VH}:flags=bicubic,boxblur=36:3,eq=brightness=-0.16:saturation=0.9[bg{i}];"
                 f"[s{i}b]crop=818:818:{x}:0,scale={FG}:{FG}:flags=lanczos[fg{i}];"
                 f"[bg{i}][fg{i}]overlay=0:{FG_Y}:shortest=1,setsar=1")
            # headline over the top band
            if it.get("head"):
                v += (f",drawtext=fontfile={FONT_ITALIC}:textfile={txt(f'vh{i}', it['head'])}:fontsize=84:fontcolor=0xf3ece0:"
                      f"x=(w-text_w)/2:y=170:alpha={fade_alpha(d, 0.35, 0.3)}")
            # burned-in dialogue captions
            for ca, cb, text in cues:
                if it["tl"] <= ca < it["tl"] + d:
                    v += (f",drawtext=fontfile={FONT_BOLD}:textfile={txt(f'vc{i}', text.replace(chr(10), ' '))}:fontsize=76:fontcolor=white:"
                          f"borderw=5:bordercolor=black@0.85:x=(w-text_w)/2:y=1560:enable='between(t,{ca-it['tl']:.3f},{cb-it['tl']:.3f})'")
            v += (f",drawtext=fontfile={FONT_BODY}:text='Concept demo edit  |  Film (c) Blender Foundation, CC BY 3.0':fontsize=27:"
                  f"fontcolor=0xf3ece0@0.6:x=(w-text_w)/2:y=1830")
            v += f",fade=t=in:st=0:d=0.05" if i else ""
            if nxt_title: v += f",fade=t=out:st={d-0.5:.2f}:d=0.5"
            fc.append(f"{v}[v{i}]")
            a += f",afade=t=in:d=0.05,afade=t=out:st={d-0.05:.3f}:d=0.05"
        else:
            v = (f"color=c=0x0b0b0d:s={VW}x{VH}:r={FPS}:d={d},format=yuv420p,"
                 f"drawtext=fontfile={FONT_DISPLAY}:text='SINTEL':fontsize=170:fontcolor=0xf3ece0:x=(w-text_w)/2:y=780:alpha={fade_alpha(d, 0.6, 0.6)},"
                 f"drawbox=x=(iw-80)/2:y=1000:w=80:h=3:color=0xc9a35c@1:t=fill,"
                 f"drawtext=fontfile={FONT_BOLD}:text='VERTICAL CUT BY ALEX MERCER PROJECTS':fontsize=26:fontcolor=0xc9a35c:x=(w-text_w)/2:y=1040:alpha={fade_alpha(d, 0.9, 0.6)},"
                 f"drawtext=fontfile={FONT_BODY}:text='A concept demo edit for social.':fontsize=30:fontcolor=0xf3ece0@0.85:x=(w-text_w)/2:y=1090:alpha={fade_alpha(d, 1.0, 0.6)},"
                 f"drawtext=fontfile={FONT_BODY}:text='Film (c) Blender Foundation, CC BY 3.0':fontsize=26:fontcolor=0xf3ece0@0.55:x=(w-text_w)/2:y=1830:alpha={fade_alpha(d, 1.0, 0.6)}")
            fc.append(f"{v}[v{i}]")
            a += f",afade=t=in:d=0.2,afade=t=out:st={d-1.4:.3f}:d=1.4"
        fc.append(f"{a}[a{i}]")
    n = len(tl)
    fc.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vout][aout]")
    script = f"{WORK}/vertical.filter"; open(script, "w").write(";\n".join(fc))
    pre = f"{WORK}/vertical_pre.mkv"
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-/filter_complex", script, "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-crf", "26", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", pre])
    master(pre, "media/vertical.mp4")
    return tl, total


# ---- audio master, captions, EDL ---------------------------------------------------------------------
def measure(path):
    r = subprocess.run(["ffmpeg", "-nostdin", "-i", path, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True)
    return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])

def master(pre, out):
    m = measure(pre)
    af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", pre, "-c:v", "copy", "-af", af, "-ar", "48000",
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out])

def write_captions(cues, base):
    with open(base + ".srt", "w", encoding="utf-8") as f:
        for i, (a, b, t) in enumerate(cues, 1):
            f.write(f"{i}\n{fmt(a)} --> {fmt(b)}\n{t}\n\n")
    with open(base + ".vtt", "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for a, b, t in cues:
            f.write(f"{fmt(a, '.')} --> {fmt(b, '.')}\n{t}\n\n")

def tc(sec):
    fr = round(sec * FPS)
    return f"{fr//(FPS*3600):02d}:{fr//(FPS*60)%60:02d}:{fr//FPS%60:02d}:{fr%FPS:02d}"

def write_edl(tl):
    """CMX 3600 style list of the picture clips, opens in Resolve, Premiere and most others."""
    lines = ["TITLE: SINTEL TRAILER CUT", "FCM: NON-DROP FRAME", ""]
    n = 0
    for it in tl:
        if it.get("type", "clip") != "clip":
            continue
        n += 1
        a, b = it["start"], it["start"] + it["dur"]
        lines.append(f"{n:03d}  SINTEL   AA/V  C        {tc(a)} {tc(b)} {tc(it['tl'])} {tc(it['tl'] + it['dur'])}")
        lines.append(f"* COMMENT: {it['note']}")
    open("edit/trailer.edl", "w").write("\n".join(lines) + "\n")

def write_shotlist(tl):
    with open("edit/shotlist.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["#", "type", "timeline_in", "timeline_out", "source_in", "source_out", "seconds", "note"])
        n = 0
        for it in tl:
            ty = it.get("type", "clip")
            if ty == "clip":
                n += 1
                w.writerow([n, "clip", fmt(it["tl"], "."), fmt(it["tl"] + it["dur"], "."), fmt(it["start"], "."), fmt(it["start"] + it["dur"], "."), it["dur"], it["note"]])
            else:
                w.writerow(["", ty, fmt(it["tl"], "."), fmt(it["tl"] + it["dur"], "."), "", "", it["dur"], it.get("text", "title and credit")])


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    sp = "edit/build-summary.json"
    summary = json.load(open(sp)) if os.path.exists(sp) else {}
    if which in ("all", "trailer"):
        tl, total, cues = build_trailer(); summary["trailer_seconds"] = round(total, 4)
    if which in ("all", "vertical"):
        tl, total = build_vertical(); summary["vertical_seconds"] = round(total, 4)
    json.dump(summary, open("edit/build-summary.json", "w"), indent=1); print(summary)
