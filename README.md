# Sintel, cut two ways: a trailer and a vertical social edit (concept demo)

A video editing sample. One open-licensed short film, *Sintel* (Blender Foundation, CC BY 3.0), cut into a 53 second widescreen trailer and a 29 second vertical social edit, with captions, an edit list, a shot list and a loudness-checked mix. It is a demo to show editing work. It is not client work and not an official trailer.

Live page: https://alexmercerprojects.com/sintel-edit-reel/

## What's here

- `index.html` the page: both cuts, a clickable timeline with a note on every shot, the reframing figures, the file list and the check results.
- `media/` the finished files: `trailer.mp4` (1280 x 544), `vertical.mp4` (1080 x 1920), and the trailer captions as `.srt` and `.vtt`.
- `edit/edl.json` the edit decision list the cuts are built from. `edit/trailer.edl` is the same list in CMX 3600 form, `edit/shotlist.csv` is the shot list.
- `tools/` the build, the checks and the page generator.
- `checks.txt` output of the checks on the finished files.

## Key features

- Four-act trailer with title cards that borrow the next shot's score, so there is no dead air under a card
- A separate square crop for every shot in the vertical cut, over a blurred backdrop, with headlines and burned-in dialogue captions
- Trailer captions retimed from the film's own subtitles and checked for line length and reading speed
- Loudness matched in two passes to -16 LUFS with peaks under -1 dBFS, on both cuts
- A standard edit list and a shot list with a note on every decision
- A build that fails if a title card would carry half a line of dialogue, plus checks on the finished files

## Build

Needs Python 3 with fontTools, brotli and Pillow, and ffmpeg 7 or newer. The film is not in this repository. Download `Sintel.2010.1080p.mkv` from https://download.blender.org/demo/movies/ and put it at `src/sintel1080.mkv`.

```
python3 tools/prep_fonts.py   # static fonts from the variable ones
python3 tools/build.py        # both cuts, captions, edit list, shot list
python3 tools/figures.py      # reframing figures and posters
python3 tools/check.py        # checks.txt, exits 1 if anything fails
python3 tools/page.py         # index.html
```

## Licenses

Code, page and documents are MIT. The film and the video files in `media/`, which are made from it, are under CC BY 3.0 as set by the Blender Foundation: (c) copyright Blender Foundation | durian.blender.org. Fonts are under the SIL Open Font License 1.1. See `CREDITS.md`.
