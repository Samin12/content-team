# Editor scripts

Turn a post's `deck.json` into slides. Everything renders through HyperFrames
(`npx --yes hyperframes@0.9.13`), which turns the HTML into PNGs or MP4s.

## Requirements

- Node.js 22 or newer (HyperFrames needs it; the first run downloads HyperFrames and its own Chrome)
- Python 3.9 or newer (standard library only)
- ffmpeg is optional: with it you get `out/contact.jpg` from the finished slides; without it the
  contact sheet comes from HyperFrames' snapshot instead

## build_deck.py

```
python build_deck.py <post_dir> [--brand <brand_dir>] [--only 3] [--check]
```

Reads `<post>/deck.json` and the brand's `layouts/*.html`, `layouts/layouts.css`, `tokens.css` and
`fonts/`, and writes `<post>/build/`: a complete HyperFrames project (`index.html` with one section per
slide, `hyperframes.json`, `package.json`, `manifest.json`, the assets the slides use, fonts, tokens and
`vendor/gsap.min.js`). `build/` is safe to delete.

- `--brand`: the brand folder. Default: `<post>/../../brand`; if that has no `layouts/`, the starter set
  in `editor/starter/` is used (and the script says so).
- `--only 3`: build just slide 3 (handy while fixing one slide).
- `--check`: after building, run HyperFrames lint and the overflow check. The overflow check opens the
  page in HyperFrames' Chrome, jumps to the end of each slide and prints, per slide, `OK` or what
  overflows: content bigger than its box (by how many px), text outside the slide, or a word broken
  across two lines (`"OUTLIE / R"`). Two warnings never fail the check: text in the bottom 120px, only on
  a tall 9:16 deck (1080x1920, reels and stories, where Instagram's buttons sit; a 4:5, 3:4 or square
  carousel has only the dots over it), and `sparse`: the slide's text covers under 16% of it (each line
  counted as its width x its font size), its largest text is under 60px and pictures cover under 25%, so
  it will look like an empty page on a phone (use a bigger layout such as `statement`, or bigger type).
  Results, with each slide's text cover and largest font, also go to `build/overflow.json`.

The page the build writes sets two things layouts can use: `--safe-bottom` (120px on a 9:16 deck, 0px
otherwise; the starter pads each slide's bottom by `var(--pad) + var(--safe-bottom)`), and `data-fit`:
`data-fit="<max lines>"` on a text element shrinks its font size from the CSS size until the text fits that
many lines and its box width, so a word never has to break (`data-fit-min="<px>"` sets the floor, default
40% of the CSS size). The starter's `cta` keyword (`data-fit="1"`) and `statement` title (`data-fit="4"`)
use it.

It stops with a clear message (exit 1) for an unknown layout, a placeholder with no field, or a field
pointing at a missing asset. It warns about fields the layout does not use. Exit 3 means `--check`
found overflow or lint errors.

## render.py

```
python render.py <post_dir> [--stills | --video] [--only 3] [--brand <brand_dir>] [--no-build] [--check]
```

Builds first (same as build_deck.py), then writes `<post>/out/`:

- `--stills`: `slide-01.png ...`, each slide at full size, taken 0.2 s before its end (everything has
  built in and holds).
- `--video`: `slide-01.mp4 ...`, each slide's own window, H.264, CRF 14, 30 fps.
- Neither flag: whatever `deck.json` `"output"` says (default stills).
- `contact.jpg`: all slides in a grid.
- `caption.txt`: the `## Caption` section of `copy.md`, if there is one.

`--only 3` renders slide 3 and leaves the other files in `out/` alone. `--no-build` reuses `build/` as
it is. `--check` runs the lint + overflow check first and stops if it fails.

## preview.py

```
python preview.py <brand_dir> [--out <dir>] [--size 1080x1350] [--no-check]
```

Shows every layout in `<brand>/layouts/` (the starter's and any the brand added), filled with sample text,
as one contact sheet. It reads each layout's placeholders to find its fields and fills them by name:
title-like fields get a headline, `body` a sentence or two, lists 3 items, number-like fields a number,
`keyword` one word, pictures a neutral grey placeholder (a short grey MP4 for a background video, when
ffmpeg is installed). Optional text fields are filled too, and a layout with an optional picture gets a
second slide with it ("cover" and "cover (with bg)"). It writes a preview post to `--out` (default
`<brand>/../posts/_preview`: `deck.json`, `assets/`, `build/`, `out/`), runs the lint + overflow check
(reported, not fatal), renders stills and prints which slide shows which layout. The sheet is
`<out>/out/contact.jpg`. The folder is cleared on every run; it refuses a folder holding a `deck.json` it
didn't write.

## overflow_check.mjs

Used by `--check`. Can be run on its own:

```
node overflow_check.mjs <post>/build/index.html --chrome "<path from: npx --yes hyperframes@0.9.13 browser path>" [--sparse-cover 0.16] [--sparse-font 60]
```

Mark decoration that may bleed off its box with `data-allow-overflow`, and decoration that may sit in
the bottom 120px of a 9:16 deck with `data-decor`.
