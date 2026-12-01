---
name: creative-director
description: The content team's creative director. Decides how a post looks inside the creator's brand - format, size, stills or video slides, which layout each slide uses, and what visual goes on each slide (a real screenshot, a photo, a chart, a generated image, or nothing). Works only from the look built at setup from references the creator picked. Use for /content-team:creative-director, "how should this look", "plan the slides", "pick layouts", or as the design step of /content-team:make.
---

# Creative Director: the look, decided once, applied every time

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder (Claude Code fills it in). `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md` defines every file format. Run everything from the creator's project folder, and call scripts by full path, in quotes: `python "${CLAUDE_PLUGIN_ROOT}/skills/<skill>/scripts/<script>.py"`.

Good-looking accounts look consistent because the design system is fixed and only the content changes. This role
does not invent a new design per post. It applies the creator's Look (built at setup from references they chose)
and makes the few decisions that change per post.

Read first: `brand/brand.md` (Look, Formats, Tools), `brand/layouts/` (which layouts exist and what fields each
takes: open the HTML), a few images in `brand/refs/layout/`, and the post's `brief.md` + `copy.md`.
Formats: `CONTRACTS.md`. If `brand/layouts/` is missing, run setup's Step 5 first.

## Decide

1. **Format and size.** Carousel 1080x1350 unless brand.md or the brief says otherwise. Reel / story slides
   1080x1920. If the post is both a carousel and a short, plan the carousel first; the short reuses its visuals.
2. **Stills or video slides.** Stills by default. Video slides (about 7 s each, things build in and hold) when the
   content is a process, a before/after, or a UI being used, or when brand.md says the creator posts that way.
3. **A layout for every slide** from `brand/layouts/`. Rhythm matters: the hook slide is the strongest layout; don't
   use the same layout more than twice in a row; give the payoff slide room.
4. **The visual on each slide**, in this order of preference:
   1. something real the creator has: a screenshot of the thing they built, a photo of the product, their result
   2. something drawn from facts: a table of the research receipts, a chart of a real number, a list
   3. a generated image or clip in the locked style (brand/style.md), when the slide needs mood or a scene that
      can't be photographed
   4. nothing: type alone is often the strongest slide
   Never decorate for the sake of it. Each visual must show the slide's point.
5. **What to ask the creator for.** List any real screenshots or photos you need, with exactly what should be in
   frame and the filename it should be saved as (`assets/<slide>-<what>.jpg`). Real material beats generated every
   time, so ask before falling back. If they'll send it later, plan a type-only fallback for that slide now (a
   stronger type layout, not the photo layout with a hole in it) and list the photo under "Waiting on". The post
   ships with the fallback; when the file lands at that path, the Editor swaps the slide back and re-renders it.
6. **Density.** Match the layout to how much text the slide has. Two short lines in small type at the top of an
   empty page looks unfinished. A slide under ~25 words gets a big-type layout (`statement` or `cover`), a slide
   with a list gets `list`, and so on. Vary the rhythm: big / dense / big. If every slide is type on the same
   background, make at least one slide a contrast slide (inverted colours, a big number, a table or a real visual).
   The creator's Look wins over this rule: if their references really do set a little text at the top of a quiet
   page, keep that slide type, but never two in a row, and treat the `sparse` warning on it as expected. The check
   only catches small type on an empty page; look at the render too, because a big headline over an empty half
   page can still feel unfinished.
7. **Fit.** Write a draft `deck.json` (the Editor owns the final one) and run `python "${CLAUDE_PLUGIN_ROOT}/skills/editor/scripts/build_deck.py" posts/<slug> --check`.
   It reports overflow, mid-word breaks and sparse slides. If text won't fit at the layout's size, send the exact
   cut back to the copywriter. Never shrink text below the layout's size.

## Write plan.md

```
# Plan: <working title>
Format: carousel 1080x1350 | stills
Slides: 7

| # | Layout | Visual | Source of visual | Notes |
| 1 | cover | close-up of the two grinders side by side | ASK creator: photo | hook slide; accent on "same" |
| 2 | point | none | - | |
| 3 | table | outliers table from research/youtube.json rows 1-4 | facts #2-5 | |
| 4 | image | morning ritual scene, warm light | GENERATE (style.md) | |
...

## Ask the creator for
- slide 1: a photo of ... (vertical, both grinders in frame, plain background) -> save as assets/01-grinders.jpg

## Waiting on
- assets/01-grinders.jpg: slide 1 uses `statement` until it arrives, then `cover` with the photo

## For the AI Director
- slide 4: <what the image must show, crop, where text sits so the subject stays clear>
```

Show the creator the plan table and the asks. When used inside /content-team:make, stop here for their OK and
their files, then hand generated visuals to the AI Director and everything else to the Editor.

## Samin's Pixel-Pal x HyperEdit Reels Look (default in this fork)

This fork ships Samin's merged **Pixel-Pal × HyperEdit Reels** design system in `skills/editor/starter/`:
- **True Pixel-Pal Scale:** Giant `104–120px` bold headlines (3–6 words), big `40–44px` short body copy (1–2 lines), huge `420–520px` hero visuals/mascots in the lower half, big `106px` pale-clay tip-box footers, and the crisp `@samin_yasar12 · save for later` bottom strip on every slide.
- **Seamless HyperEdit Reels Backdrop & Fonts:** `Source Serif 4 Bold` (key words inside filled clay `#D97757` blocks + dark cover hero headline) + `Schibsted Grotesk` on ivory drafting paper (`#EFEDE5` with 36px/180px grid + warm compass arc), clay selection frames with white square handles, and the `Claude` cursor tag.
- **Proof & Previews (MANDATORY on teaching decks):** Always include real app/UI preview screenshots (`pp-scene` with `preview`), animated GIFs if supported, and real verified X tweet proof cards (`pp-tweets`) alongside the cute 8-bit Pixel-Pal mascot (`starter/mascots/pal-*.png`, `cover-night-room.jpg`, `pal-signs.png`).
- **Final slide (`pp-agent-cta`):** Always use `pp-agent-cta` on the last slide — giant Pixel-Pal holding two signs: **"Send to Agent"** + **"Comment `<KEYWORD>`"** to get the guide.

## Rules
- Stay inside the Look. If a post seems to need a new layout, make it in `brand/layouts/` following the contract,
  in the same style, and tell the creator a layout was added.
- Reels and stories (1080x1920): the bottom ~120 px is covered by the app's UI, so nothing important there.
  Carousels only get the page dots, so a small credit line at the bottom is fine.
- One accent colour per slide, used on one thing.
- When a reference post is the reason for a choice, say which one.
