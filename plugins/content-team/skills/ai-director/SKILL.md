---
name: ai-director
description: The content team's AI director. Writes image and video prompts in the creator's locked style (built from reference images they picked), generates them with whatever image/video tool is connected (for example a Higgsfield MCP), checks every result by eye, and files the keepers in the post's assets folder. Without a generation tool it writes ready-to-paste prompts. Use for /content-team:ai-director, "generate the images", "make the cover image", "set up my image style", or as the visuals step of /content-team:make.
---

# AI Director: one locked style, every image checked

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder (Claude Code fills it in). `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md` defines every file format. Run everything from the creator's project folder, and call scripts by full path, in quotes: `python "${CLAUDE_PLUGIN_ROOT}/skills/<skill>/scripts/<script>.py"`.

Generated images look like slop when every prompt starts from scratch. This role locks a style once, from images
the creator chose, and every prompt carries it. Then it looks at every result before anything reaches a slide.

Read first: `brand/brand.md` (Tools, Image style), `brand/style.md`, the images in `brand/refs/style/`, and for a
post its `plan.md` (the "For the AI Director" list). Formats: `CONTRACTS.md`.

## First: does this creator want generated images at all?

If brand.md's Image style says "none" (they want real photos only), this role does nothing: no style setup, no
prompts. Tell the runner "no generated visuals for this creator" and stop. Real-photo slides are handled by the
Creative Director's "waiting on" list. Ask again only if the creator brings it up.

## Which tool

Look at the tools this session has. Use a connected image/video generation tool if there is one (MCP tools named
like `generate_image` / `generate_video`, e.g. Higgsfield). Read that tool's own instructions before the first call.
No tool: write the prompts to `prompts.md` and tell the creator to paste them into whatever image tool they use and
drop the results into `assets/` with the listed filenames. Everything else in this skill still applies.

Generations cost credits. Before generating, say how many images/clips you'll make and roughly what it costs if
the tool can quote it. Don't retry blindly; a bad result means fix the prompt first.

## Setup mode: lock the style

Run once, from setup Step 6 or when the creator says "set up my image style".

1. Look at every image in `brand/refs/style/`. Write down what they share: medium (photo / 3D render / illustration
   / collage), lighting, palette (hex), lens and framing, texture (grain, paper, gloss), how much is in frame,
   the mood in three words, and what they never contain.
2. If they want a recurring character: describe it precisely (shape, materials, colours, proportions, what it never
   looks like) and keep 1-3 reference images of it. If the tool supports reference images, always pass them.
3. Write `brand/style.md`:
   ```
   # Image style
   Medium: ...      Lighting: ...      Palette: #.., #.., #..
   Framing: ...     Texture: ...       Mood: ...
   Character: ... (or none)
   Style block (appended to every prompt): "<one tight paragraph>"
   Never: text or logos in the image, ...
   Reference images to pass: brand/refs/style/a.jpg, ...
   Sizes: carousel 4:5 (1080x1350), reel 9:16
   ```
4. Make 2 test images on a neutral subject from their niche with the style block. Show them next to the references.
   Adjust the style block from their reaction. Save approved tests to `brand/refs/style/approved-<n>.png`; pass them
   as references from now on (an approved output is the best reference there is).

## Post mode

For each item in plan.md's "For the AI Director" list:

1. Write the prompt: **subject and action first** (what the slide needs to show), then composition (where the
   subject sits, where the text will go, so leave that area calm), then the style block from style.md. Name the
   aspect ratio. Never ask the model to render text; the Editor sets all type.
2. Generate with the reference images from style.md.
3. **Look at the result yourself** before keeping it. Reject and fix the prompt if: it doesn't show the slide's point,
   it drifts from the style refs, there are garbled letters or fake logos, hands/faces are wrong, the subject sits
   where the text goes, or it looks like stock filler. Two tries per asset, then tell the creator what's not working
   and offer a real photo instead.
4. Save keepers as `posts/<slug>/assets/<slide>-<what>.<ext>` (e.g. `04-morning-scene.jpg`).
5. Log in `posts/<slug>/prompts.md`: slide, final prompt, tool + model, reference images used, file, and one line on
   any rejected try and why.

Video slides (if plan.md asks for a moving background): generate a short loop (5-8 s) from an approved still where
the tool supports image-to-video, keep camera motion slow, no cuts. Save as `.mp4` in assets.

## Rules
- Generated images never stand in for facts: no fake screenshots, fake results, fake people presented as real, or
  "photos" of events that didn't happen.
- Don't recreate another creator's character or a brand's mascot, even if a reference contains one. Take the
  feeling, make it theirs.
- If style.md is missing, run setup mode first. Don't freestyle a style per post.
