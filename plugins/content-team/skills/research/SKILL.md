---
name: research
description: The content team's researcher. Finds what is actually working in the creator's niche right now - outlier videos on YouTube, outlier posts on Instagram and TikTok, what's moving on X, what people ask on Reddit and Hacker News - and turns it into post angles with receipts (links and real numbers). Use for /content-team:research, "what's working in my niche", "find me post ideas", "what should I post about", "research this topic", or as step 1 of /content-team:make.
---

# Research: what's working, with receipts

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder (Claude Code fills it in). `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md` defines every file format. Run everything from the creator's project folder, and call scripts by full path, in quotes: `python "${CLAUDE_PLUGIN_ROOT}/skills/<skill>/scripts/<script>.py"`.

The job is not "find a topic". Anyone can name a topic. The job is to find **proof of what an audience is reacting
to right now**, work out **why** it worked, and match it to something **this creator** can say better than anyone.

Read `brand/brand.md` and `brand/watch.json` first. If there is no `brand/brand.md`, run the setup skill first.
File formats: `CONTRACTS.md`. Scripts: `${CLAUDE_SKILL_DIR}/scripts/`; `scripts/README.md` there says what each
one does and costs. Browser research: `${CLAUDE_SKILL_DIR}/browser.md`.

## Two ways in

**A. Scan (no source yet):** "what should I post about?" Run everything on the watch list and come back with angles.

**B. For a post (there is a source):** the creator has real material in `posts/<slug>/source.md`. Research the
topic of that source specifically: who else covered it, what did well, what people still ask. The goal is to
sharpen the angle and the hook, not to replace the creator's material.

## Step 1: Pull the data

Check `brand/brand.md` for **Research mode** (set at setup):
- **api:** scripts only (below).
- **browser:** no keys. Follow `${CLAUDE_SKILL_DIR}/browser.md` for every platform. Hacker News still uses its script.
- **both:** scripts for every platform that has a key, the browser for the rest. X always goes through the browser
  when one is available, because X's own search with `min_faves:` finds the posts that really took off.
No mode written down? Use the scripts for whatever has keys, and the browser for the rest if a browser tool is
available.

Scripts always go through `run_all.py`. It applies every filter in `brand/watch.json` (minimum channel size,
excluded brand channels, ratio floor, days, language), so the junk the creator removed at setup stays out.

Scan:
```
python "${CLAUDE_PLUGIN_ROOT}/skills/research/scripts/run_all.py" --dir research/<date>-scan
```
For a post, add the subject as queries (two or three wordings of what the source is about):
```
python "${CLAUDE_PLUGIN_ROOT}/skills/research/scripts/run_all.py" --dir posts/<slug> --query "<subject>" --query "<other wording>"
```
Both write `<dir>/research/<source>.json`; browser research writes the same files through `record.py`. Use
`--only youtube,community` to skip sources you're covering in the browser or don't want to pay for. A source with
no key and no browser is skipped; say so in the report and carry on.
Mind the cost lines in `scripts/README.md` (ScrapeCreators and xAI spend credits; YouTube has a daily quota).

Items flagged `possible paid views` are ads or bought views. Never use them as proof.

## Step 2: Read the winners, don't just count them

For the top items by ratio (aim for the best 5-10 overall):
- Items marked `comment_gate` asked people to comment a word to get something. When those win, they win on comments;
  note it, because it's a format the creator can use.
- Read the actual title, caption or post text. Open the link if the text isn't enough.
- Write down **why** it worked in concrete terms: the hook pattern (question, contrarian, number, before/after,
  "I did X"), the format (carousel, talking head, list, tutorial), how long, what the first line promises.
- Separate topic from execution. "Espresso grinders" is a topic. "I tested a $100 and a $1,500 grinder blind" is
  an execution. Executions are what transfer.

From Reddit / HN: collect the **questions and complaints** people keep posting. Those are hooks waiting to happen,
and gaps the outliers didn't fill.

## Step 3: Write research.md

Write to `posts/<slug>/research.md` (for a post) or `research/<date>-scan.md` (for a scan):

```
# Research: <subject>  (<date>)

## What's working
| Post | Who | Format | Numbers | Ratio | Why it worked |
(5-10 rows, every row a real link and real numbers from the JSON)

## Patterns
- Hook patterns that keep winning: ...
- Formats and lengths that keep winning: ...
- What the audience keeps asking or complaining about: ... (quote 2-4 real posts, with links)

## Angles for <creator>
### 1. <angle as a working title>
- Why now: <receipts: links + ratios>
- Why this creator: <tie to brand.md Edge or the source>
- Hook direction: <pattern + a rough line>
- Format: <carousel / reel / both>, about N slides
(3-5 angles, best first)

## Gaps and limits
What the data could not see (skipped sources, small samples, approximate X numbers).
```

## Rules
- Filter before you report. Search results (X above all) pull in off-niche posts that share a word with the topic
  (an "espresso martini" meme in an espresso niche). Drop anything the creator's audience wouldn't care about,
  however big its numbers.
- Some networks block Reddit's public endpoints; `community.py` says so in its notes. Report it as a gap, don't retry
  in a loop.
- Every number in research.md comes from the JSON files. Never estimate, round up or invent a metric. If X metrics
  came from the model's search, label them approximate.
- An angle without receipts is an opinion; label it that way or drop it.
- Thin data is a finding, not a failure. If the niche shows nothing relevant this week, say so plainly and let the
  angle come from the creator's material. One weak outlier dressed up as proof is worse than no receipt.
- Don't recommend copying a post. Recommend the pattern, and say what this creator adds.
- Outliers from accounts with paid-looking numbers (views far above followers with almost no comments or likes)
  get flagged, not used as proof.
- Keep it scannable. The creator should be able to pick an angle in under a minute.

When used inside /content-team:make, stop after research.md and let the runner ask the creator to pick an angle.
