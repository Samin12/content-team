---
name: make
description: Runs the whole content team on one post - Research, Copywriter, Creative Director, AI Director, Editor - from something real the creator has (notes, a transcript, a voice memo, a link to their work), stopping for their OK at the angle, the copy and the final slides. Can start at any step. Use for /content-team:make, "make a post about this", "turn this into a carousel", "run the content team", "make a carousel and a short from this".
---

# Make: one post, start to finish

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder (Claude Code fills it in). `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md` defines every file format. Run everything from the creator's project folder, and call scripts by full path, in quotes: `python "${CLAUDE_PLUGIN_ROOT}/skills/<skill>/scripts/<script>.py"`.

This runs the five roles in order and hands files between them. Each role is its own skill; follow that skill's
SKILL.md when you reach its step. File formats: `CONTRACTS.md`.

## Before anything

1. No `brand/brand.md` in the project folder? Run the setup skill first, then come back.
2. Get the real material. Ask what this post is made from if they didn't say. A link, a file, pasted notes, a
   transcript or "let me talk you through it" all work. A bare topic isn't enough; ask the copywriter's Step 0
   question to get something real.
3. Make the post folder `posts/<YYYY-MM-DD>-<short-slug>/` and save the material as `source.md` (keep links and
   where it came from at the top).

## The run

| Step | Role (skill) | Writes | Stop for the creator? |
|---|---|---|---|
| 1 | research | research.md, research/*.json | **Yes:** pick an angle (or "use my own angle") |
| 2 | copywriter | brief.md, facts.md, copy.md | **Yes:** OK the hook and slides |
| 3 | creative-director | plan.md | **Yes, if** it asks for their photos/screenshots; otherwise show the plan and keep going |
| 4 | ai-director | assets/, prompts.md | Only if generation fails twice or costs more than they expect. Skipped when brand.md's Image style is "none" |
| 5 | editor | deck.json, build/, out/ | **Yes:** the contact sheet + caption, for final OK |

Before each step, say in one line which role is starting. After each stop, carry their answer into the next step.

## Starting partway

- "I already know the angle" → skip research's scan; still run research in "for a post" mode if it's quick and
  keys exist, because receipts make the hook better. Write brief.md from their angle.
- "Just write it" → copywriter only. "Just design this copy" → start at creative-director with their text as
  copy.md. "Re-render" → editor only.
- If a later step finds a problem (copy doesn't fit, a visual can't be made), go back one step and fix it there,
  so the files stay the source of truth.

## Photos that come later

If the Creative Director asked for photos the creator will send later, render now with the fallback layouts and list
what's still open (plan.md "Waiting on") in your end summary, with the exact filenames. When they drop the files in
`assets/` and say so, re-run only the Editor; it swaps those slides back to their photo layouts.

## Carousel and short from one post

If they want both: the copywriter writes the slides AND the Script section; the creative director plans the
carousel; the editor renders the carousel (stills or video slides). For the short, render the same deck as video
slides at 1080x1920 if they post faceless, or hand them the script + the video slides to use as graphics over their
talking-head footage.

## At the end

Summarise in a few lines: what was made (files in `out/`), the hook used, what the research said made it a good
bet, and one thing to watch when it goes up (e.g. "check saves vs the last carousel"). Don't post anything; posting
is the creator's call.
