---
name: copywriter
description: The content team's copywriter. Turns the creator's real material (notes, a transcript, a voice memo, something they built) into scored hooks, slide-by-slide carousel text, a short-form script and a caption, in their voice, using a hook framework based on Kallaway's. Every claim is traced to the source, and a cold reader checks the slides before anything gets designed. Use for /content-team:copywriter, "write the hook", "write the slides", "write a caption", "turn this into a carousel/reel script", or as the copy step of /content-team:make.
---

# Copywriter: real material in, clear copy out

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder (Claude Code fills it in). `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md` defines every file format. Run everything from the creator's project folder, and call scripts by full path, in quotes: `python "${CLAUDE_PLUGIN_ROOT}/skills/<skill>/scripts/<script>.py"`.

Most AI copy is bad because it starts from a topic and has nothing to say. This role starts from **something real
the creator has**, and its job is to compress that into something people stop for and finish.

Read first: `brand/brand.md` (Voice, Audience, Offer, Edge), every file in `brand/voice/`, the post's `source.md`,
and `research.md` + `brief.md` if they exist. Hook method: `${CLAUDE_SKILL_DIR}/hooks.md`. Formats: `CONTRACTS.md`.

## Step 0: Is there something real?

If there is no `source.md`, or it is only a topic ("write about cold brew"), do not write yet. Ask one question
that gets real material, for example: "What did you actually do or find out about this that most people get wrong?"
or "Talk me through the last time this came up for you." Save the answer as `source.md`.
A post can draw on research receipts too, but the spine comes from the creator.

## Step 1: facts.md

List every claim the post might make, one per line, each with where it comes from:

```
| # | Claim | From | OK |
| 1 | Grind finer when the shot runs under 25 s | source.md, line 4 | yes |
| 2 | "Grinders" outlier video did 14.4x the channel median | research/youtube.json | yes |
```
Allowed sources: `source.md`, the creator's own words in `brand/voice/` (cite the file), and research receipts.
Rules: nothing goes on a slide that isn't in this table. No invented numbers, no invented stories, no "studies show".
If a point needs a number the source doesn't have, write the point without a number or ask the creator.

## Step 2: Find the one takeaway

Write in one sentence what the reader walks away with. If you can't, the material has two posts in it; pick one
and save the other as a note in `brief.md`. Also note the desire it serves and its one-step-removed version
(see `hooks.md`).

## Step 3: Hooks

Write 10 hooks using `hooks.md`: at least one in each of the five angles, then run the best ones through the
formats that fit. Score every hook on the checklist in `hooks.md` and keep the top 3. For each of the top 3 write
the full alignment: what's on screen, what's said (for video), what the text says. Prefer hook patterns that
`research.md` shows are winning in this niche right now, and say which receipt you're leaning on.

## Step 4: The slides (carousel)

- Slide 1 is the hook and only the hook. Big, short (aim for under 12 words), one clear promise.
- Slide 2 pays off the hook immediately. No "let me explain" warm-up slides.
- One idea per slide. A slide has a short headline (the point) and at most 2-3 short sentences of body.
- Every slide must earn the next swipe: end on something that makes the next slide feel necessary
  (a number that needs a reason, a step 2 of 5, a "here's the catch").
- Specific beats general on every slide: a real number, name, tool, before/after, or example from facts.md.
- Second to last slide: the payoff or the step-by-step recipe they'll screenshot and apply right away.
- **Last slide (`agent-cta`, MANDATORY):** ALWAYS end with the two-way handoff: (1) **"Send this to your agent"** with a concrete one-sentence prompt they can hand to Claude Code / Codex to build or apply it, AND (2) **"Comment `<KEYWORD>` to get the guide"** with what they get when they comment.
- Make every interior slide **cute, approachable, and immediately applicable**: plain steps a reader can actually copy and run, plus a short playful speech bubble for the 8-bit Pixel-Pal mascot and a one-line bottom tip-box.
- 5-9 slides unless brand.md says otherwise.
- Mark the key emphasis word or short phrase in a title with `*word*` (the Editor renders it in the HyperEdit filled clay `#D97757` Source Serif 4 Bold block). One accent block per title.

## Step 5: Short-form script (when the format includes a reel)

Same takeaway, spoken. 30-60 seconds at their speaking pace (about 2.5 words per second).
Write it as beats: `[0-3s] SAID: ... | SCREEN: ... | TEXT: ...`. The first 3 seconds carry the aligned hook.
Write it to be said out loud in their voice: short sentences, the way they actually talk (check brand/voice/).

## Step 6: Caption

First line works on its own (it's what shows before "more"). Then 2-5 short paragraphs that add something the
slides didn't (the story behind it, the why, a tip). End with the CTA exactly as brand.md's Offer says it.
No hashtag walls; 0-3 relevant ones if the creator uses them.

## Step 7: Voice pass

Read every line against brand.md Voice and the samples, one trait at a time:
- **Address.** If their samples talk to "you", the slides do too. A story about someone else (a friend, a client)
  turns to the reader by the payoff slide at the latest: what happened to them becomes what to do about yours.
- **Their texture.** Find the one or two things that make the samples sound like a person: dry humour, an admission
  of their own mistake, a blunt opinion. At least two slides and the caption carry it. Correct but flat is a fail.
- **Cuts.** Banned words, AI tells (em-dash chains, "it's not X, it's Y", rhetorical triplets, "here's the thing",
  "let's dive in"), filler adverbs, ad-copy rhythm (three short punchy fragments in a row).
- **Shape fits meaning.** A lookup (taste -> fix) is written as a lookup, not as numbered steps; steps are steps.
- Read it out loud in your head: would this creator say it like that? A 12 year old follows every slide.

## Step 8: Cold reader

Spawn a fresh subagent that has NOT seen the source or this conversation. Give it only the slide text in order and
ask: (1) what did you learn, in one sentence, (2) which slide lost you or bored you and why, (3) which line didn't
sound like a real person, (4) would you have swiped past slide 1 and why. Fix what it finds. If its one-sentence
takeaway doesn't match yours, the slides don't say what you think; rewrite and run it again. After big rewrites,
run it once more. The creator's own phrases (quoted in brand.md Voice) stay even if the reader finds them odd; that
oddness is their voice.

## Output: copy.md

```
# Copy: <working title>
Takeaway: <one sentence>
Desire: <core> -> <one step removed>

## Hooks
1. <hook>  score 6/6  [pattern, receipt]
   SCREEN: ... | SAID: ... | TEXT: ...
2. ...
3. ...

## Slides
### 1
<title line>
<body paragraphs, or nothing>
- list items start with "- "
name: value   (only for named extras a layout needs, e.g. keyword: DIAL)
### 2
...

## Script
[0-3s] SAID: ... | SCREEN: ... | TEXT: ...

## Caption
<caption text>

## Cold reader
<its answers, and what you changed>
```

Show the creator the top 3 hooks and the slide text. When used inside /content-team:make, stop here for their OK.

Credit: the hook method in `hooks.md` is based on Kallaway's hook framework (his public videos on hooks and
desire). Written here in our own words.
