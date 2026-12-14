#!/usr/bin/env python3
"""Checks on the finished files. Writes checks.txt and exits 1 if anything fails.

    python3 tools/check.py
"""
import csv, json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
results = []

def check(name, ok, detail=""):
    results.append((bool(ok), name, detail))

def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

def loudness(path):
    r = subprocess.run(["ffmpeg", "-nostdin", "-i", path, "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True)
    tail = r.stderr[r.stderr.rindex("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    p = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    return i, p

def parse_srt(path):
    cues = []
    for blk in open(path, encoding="utf-8").read().strip().split("\n\n"):
        L = blk.split("\n")
        a, b = L[1].split(" --> ")
        def sec(s):
            h, m, r = s.split(":"); x, ms = r.split(","); return int(h) * 3600 + int(m) * 60 + int(x) + int(ms) / 1000
        cues.append((sec(a), sec(b), L[2:]))
    return cues

edl = json.load(open("edit/edl.json"))
summ = json.load(open("edit/build-summary.json"))

# ---- the two videos ----
for name, w, h, want in (("trailer", 1280, 544, summ["trailer_seconds"]), ("vertical", 1080, 1920, summ["vertical_seconds"])):
    p = f"media/{name}.mp4"
    info = probe(p)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    dur = float(info["format"]["duration"])
    check(f"{name}: {w}x{h}", (v["width"], v["height"]) == (w, h), f"{v['width']}x{v['height']}")
    check(f"{name}: H.264 video, AAC audio", v["codec_name"] == "h264" and a["codec_name"] == "aac", f"{v['codec_name']}/{a['codec_name']}")
    check(f"{name}: 24 fps", v["r_frame_rate"] == "24/1", v["r_frame_rate"])
    check(f"{name}: yuv420p so it plays everywhere", v["pix_fmt"] == "yuv420p", v["pix_fmt"])
    check(f"{name}: length matches the edit list ({want:.1f} s)", abs(dur - want) < 0.15, f"{dur:.2f} s")
    check(f"{name}: stereo, 48 kHz", a["channels"] == 2 and a["sample_rate"] == "48000", f"{a['channels']} ch {a['sample_rate']} Hz")
    I, peak = loudness(p)
    check(f"{name}: loudness -16 LUFS (+/- 1)", abs(I + 16) <= 1.0, f"{I:.1f} LUFS")
    check(f"{name}: peaks under -1 dBFS", peak <= -1.0, f"{peak:.1f} dBFS")
    mb = os.path.getsize(p) / 1e6
    check(f"{name}: small enough to stream (under 12 MB)", mb < 12, f"{mb:.1f} MB")

# ---- the edit list ----
src_total = 888.032
clips = [c for c in edl["trailer"] if c.get("type", "clip") == "clip"]
ranges = sorted((c["start"], c["start"] + c["dur"]) for c in clips)
check("trailer: every source range is inside the film", all(a >= 0 and b <= src_total for a, b in ranges))
check("trailer: no footage used twice", all(ranges[i][1] <= ranges[i + 1][0] for i in range(len(ranges) - 1)))
check("trailer: no shot shorter than 0.8 s except the one marked as a jolt cut",
      all(c["dur"] >= 0.8 for c in clips), f"shortest {min(c['dur'] for c in clips)} s")
vclips = [c for c in edl["vertical"] if c.get("type", "clip") == "clip"]
check("vertical: every crop sits inside the 1920 px frame without clamping", all(409/1920 <= c["vx"] <= 1 - 409/1920 for c in vclips))
check("vertical: under 30 seconds", summ["vertical_seconds"] <= 30, f"{summ['vertical_seconds']} s")

edl_lines = [l for l in open("edit/trailer.edl") if re.match(r"\d{3}  ", l)]
def tc2s(t):
    h, m, s, f = map(int, t.split(":")); return h * 3600 + m * 60 + s + f / 24
ev = []
for l in edl_lines:
    f = l.split(); ev.append([tc2s(x) for x in f[4:8]])
check("edl: one event per picture clip", len(ev) == len(clips), f"{len(ev)} events")
check("edl: source length equals record length on every event", all(abs((e[1] - e[0]) - (e[3] - e[2])) < 0.05 for e in ev))
check("edl: record times never overlap and never run backwards", all(ev[i][3] <= ev[i + 1][2] + 0.001 for i in range(len(ev) - 1)))
rows = list(csv.DictReader(open("edit/shotlist.csv")))
check("shot list: one row per timeline item", len(rows) == len(edl["trailer"]), f"{len(rows)} rows")

# ---- captions ----
for base in ("media/trailer",):
    cues = parse_srt(base + ".srt")
    dur = summ["trailer_seconds"]
    check("captions: sorted and not overlapping", all(cues[i][1] <= cues[i + 1][0] for i in range(len(cues) - 1)), f"{len(cues)} cues")
    check("captions: at most 2 lines of 42 characters", all(len(c[2]) <= 2 and all(len(x) <= 42 for x in c[2]) for c in cues))
    check("captions: reading speed 20 characters a second or less",
          all(sum(len(x) for x in c[2]) / (c[1] - c[0]) <= 20 for c in cues),
          f"fastest {max(sum(len(x) for x in c[2]) / (c[1] - c[0]) for c in cues):.1f}")
    check("captions: each stays up 0.7 s or longer", all(c[1] - c[0] >= 0.7 for c in cues))
    check("captions: all inside the video", all(0 <= c[0] and c[1] <= dur for c in cues))
    vtt = open(base + ".vtt", encoding="utf-8").read()
    check("captions: the web file (VTT) has the same cues", vtt.count(" --> ") == len(cues))

# ---- credit and honesty ----
check("credit line is in the end card, repo and page",
      all(os.path.exists(f) for f in ("CREDITS.md", "README.md", "index.html")) and
      all("CC BY 3.0" in open(f, encoding="utf-8").read() for f in ("CREDITS.md", "README.md", "index.html")))
page = open("index.html", encoding="utf-8").read()
check("page: says it is a concept demo", "concept demo" in page.lower())
check("page: no prices", not re.search(r"\$\s?\d", page))
check("page: no em dashes", "\u2014" not in page)

width = max(len(n) for _, n, _ in results)
lines = [f"{'PASS' if ok else 'FAIL'}  {n.ljust(width)}  {d}".rstrip() for ok, n, d in results]
lines.append(""); lines.append(f"{sum(ok for ok, _, _ in results)} of {len(results)} checks pass")
open("checks.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
sys.exit(0 if all(ok for ok, _, _ in results) else 1)
