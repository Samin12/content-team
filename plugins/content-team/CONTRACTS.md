# Content Team: file contracts

Every skill reads and writes plain files in the user's project folder (the folder they run Claude Code in).
This is the one place those files are defined. Skills, scripts and tests follow it exactly.

## Keys

Keys live in `~/.content-team/.env` (never in the project folder, so they never get committed).
Scripts also accept the same names from the process environment, which wins.

| Name | Used by | Cost | Needed? |
|---|---|---|---|
| `YOUTUBE_API_KEY` | research: YouTube outliers | free (10,000 units/day) | strongly recommended |
| `SCRAPECREATORS_API_KEY` | research: Instagram + TikTok outliers | 10,000 free calls, then paid | recommended |
| `XAI_API_KEY` | research: what's moving on X | cents per run | optional |

Reddit and Hacker News need no key.

## Project folder

```
brand/
  brand.md            who they are, audience, offer + CTA, voice rules, banned words, tools they have
  watch.json          what research watches (schema below)
  voice/              2-5 real writing samples, .md or .txt, their words only
  refs/layout/        screenshots of posts they love the LOOK of (any creator)
  refs/style/         images they love for generated pictures/video (style, mood, character)
  tokens.css          :root design tokens + @font-face rules (schema below)
  fonts/              .woff2 files tokens.css points at
  layouts/            one <id>.html per slide layout + layouts.css (contract below)
  style.md            AI Director's locked style prompt + which refs it came from
posts/<YYYY-MM-DD>-<slug>/
  source.md           the real thing this post is made from (notes, transcript, voice memo text, link + pasted text)
  research.md         research skill's report for this post (angles with receipts)
  research/*.json     raw script output behind research.md
  brief.md            the chosen angle, the audience, the one takeaway, the format
  facts.md            every claim the post may make, each traced to source.md, brand/voice/ or a research receipt
  copy.md             hooks (scored), slide text, script, caption (format: copywriter SKILL.md "Output").
                      In ## Slides: first line = title, next lines = body, "- " lines = list items (columns
                      split by " | "), "field: value" lines = named extras (keyword: DIAL, cols: A | B)
  plan.md             Creative Director: format, size, seconds per slide, slide -> layout map, what each visual shows
  deck.json           the Editor's input (schema below)
  prompts.md          AI Director's prompts, one per asset, with the file each one became
  assets/             generated or supplied images/video, named <slide>-<what>.<ext>
  build/              the HyperFrames project the Editor builds (safe to delete)
  out/                slide-01.png ... or slide-01.mp4 ..., contact.jpg, caption.txt
```

## watch.json

```json
{
  "niche": "home espresso",
  "youtube": { "queries": ["espresso at home"], "channels": ["@lancehedrick"], "exclude": ["@SharkNinja"],
               "days": 14, "subs_min": 0, "subs_max": null, "min_ratio": 1.5, "max": 25, "min_median": 300, "language": "en",
               "paid_flag": true, "paid_like_rate": 0.004, "paid_min_views": 20000,
               "paid_subs_x": 20, "paid_subs_like_rate": 0.005 },
  "instagram": { "handles": ["someespressoaccount"], "own": "theirhandle", "days": 30, "min_ratio": 1.5 },
  "tiktok": { "handles": [], "days": 30, "min_ratio": 1.5 },
  "x": { "topics": ["espresso"], "accounts": [], "days": 7, "max": 15, "language": "en" },
  "reddit": { "subreddits": ["espresso", "coffee"], "days": 30, "max": 20 },
  "hn": { "queries": [], "days": 30, "max": 20 }
}
```
Every key is optional; the knob values shown are the defaults. Scripts skip what is empty and say so.
Topics the creator gives go in `youtube.queries` and `x.topics` (and `hn.queries` only for niches HN discusses).
Brand channels that run ads go in `youtube.exclude`. `youtube.language` (default "en", "any" = off) keeps
YouTube search results in one language and is also X's language unless `x.language` is set. `instagram.own` is recorded but never scanned. Reddit and HN
share one `days`/`max` (`reddit.*` wins). `skills/research/scripts/README.md` explains every key.
`run_all.py --query "<subject>"` is the per-post run: it searches that subject on YouTube, X, Reddit (inside
`subreddits`) and HN, and keeps every other key.

## Research script output

Every research script prints one JSON object to stdout (and writes it to `--out` if given):

```json
{
  "source": "youtube|instagram|tiktok|x|reddit|hn",
  "ran_at": "ISO-8601",
  "params": { },
  "items": [
    {
      "url": "https://...",
      "author": "@handle or channel name",
      "title": "title or first line of caption/post",
      "published": "ISO-8601",
      "format": "long|short|reel|carousel|image|post|thread|link",
      "metrics": { "views": 0, "likes": 0, "comments": 0, "shares": 0 },
      "baseline": { "metric": "views|likes|score", "median": 0, "n": 30 },
      "ratio": 4.2,
      "text": "caption / description / post text, trimmed to 600 chars"
    }
  ],
  "notes": ["anything skipped, quota hit, key missing"]
}
```
`ratio` = this item's metric / the author's own median for that metric (the outlier multiplier). `null` when there
is no baseline (X, Reddit, HN use their own score instead and leave ratio null). Instagram and TikTok (and record.py)
compute a ratio per metric (likes and comments; record.py adds views) and `ratio` is the largest: those items also
carry `"ratio_by": "likes"|"comments"|"views"`, `"ratios": {"likes": 1.2, "comments": 9.8}`, and `baseline.medians`
with each metric's median. A comments ratio only counts from 10 comments.
Optional item fields: `"comment_gate": true` + `"gate_word"` when the caption asks people to comment a word to get
something; `"published_raw"` (record.py: the date as written); `"note"` (why this item's ratio is weaker or null).
YouTube items may also carry `"flag": "possible paid views"` and a `"flag_reason"`.
`record.py` (browser research, no keys) writes the same object for youtube|instagram|tiktok|x|reddit, with
`"params": {"mode": "browser", ...}`.
Items are sorted by ratio (or score) descending; flagged YouTube items come after all unflagged ones. Scripts never crash on one bad item; they note it and go on.
Exit code 0 even when a source is skipped for a missing key (the note says so). Exit 2 only for bad arguments.

## tokens.css

```css
@font-face { font-family: "Head"; src: url("fonts/<file>.woff2") format("woff2"); font-weight: 700; }
:root {
  --bg: #f1eee8;  --ink: #141414;  --muted: #5d5a55;  --card: #ffffff;  --line: #d9d4cb;
  --accent: #1f4cff;  --accent-ink: #ffffff;
  --font-head: "Head", sans-serif;  --font-body: "Body", sans-serif;  --font-mono: "Mono", monospace;
  --pad: 72px;  --radius: 18px;
}
```
The Editor copies `brand/tokens.css` and `brand/fonts/` into the build. Paths in tokens.css are relative to `brand/`.

## Layouts

`brand/layouts/<id>.html` is ONE slide: a single root `<section class="slide l-<id>">`. Inside it:

- `{{field}}` is replaced by text. In text, `*word*` becomes `<em>word</em>` (the accent), `**word**` becomes `<b>word</b>`, a blank line becomes a new `<p>`. Everything else is HTML-escaped.
- `{{img:field}}` is replaced by an asset path (for `src=` or `url()`), resolved relative to the post folder.
- `{{list:field}}` repeats the first element marked `data-each` once per item in a list field; inside it `{{.}}` is the item text, or `{{.key}}` for object items.
- `data-anim="rise|fade|pop|wipe|type|grow|count"` + optional `data-at="<seconds into the slide>"` + optional `data-dur` animate an element in. No attribute = on screen from frame 0. `count` counts a number up to its text.
- `data-bg-video="{{img:field}}"` on the root makes that video loop behind the slide (muted).
- Fixed size: the slide is `--w` x `--h` (from deck.json). Nothing may overflow it.
- `{{list:field}}` goes as text just before the repeated element: `<ol>{{list:items}}<li data-each>{{.}}</li></ol>`.
  List items may use `{{img:.key}}`. `data-stagger="0.12"` on the `data-each` element delays item i by i x 0.12 s.
- `data-if="field"` keeps an element only when the field is present and non-empty; `data-if-not="field"` the opposite.
  Inside list items, `data-if=".key"`.
- `data-scale="{{.ratio}}"` sets `--scale` (0-1, against the largest value on the slide), for bars.
- `data-axis="y"` makes `grow` vertical. No `data-at` = an automatic sequence in document order.
- Text: a single newline is a space; a blank line starts a new `<p>` (so never put blank lines in titles);
  `***x***` is bold italic; `\*` is a literal asterisk.
- `data-allow-overflow` exempts an element from the overflow check; `data-decor` marks decoration allowed in the
  bottom 120 px of a 9:16 deck.
- Bottom safe zone: only 9:16 decks (1080x1920, reels and stories) keep text out of the bottom 120 px. The editor
  sets `--safe-bottom: 120px` there and `0px` on carousels (they only have the dots over them). Layouts pad the
  bottom with `var(--safe-bottom)`.
- `data-fit="<max lines>"` (optional `data-fit-min="<px>"`) shrinks an element's text from its CSS size until it
  fits that many lines and its box width.
- Display text never breaks inside a word (`overflow-wrap: normal; word-break: keep-all`). The overflow check fails
  a slide with a word split across lines, and warns `sparse` when text covers under 16% of the slide and nothing
  on it is 60 px or larger.
- Asset paths must be local files. URLs are refused (renders never fetch).

The starter set (`skills/editor/starter/`) mirrors `brand/` exactly: `tokens.css`, `fonts/`, `layouts/`. Its layouts:
cover, point, list, table, quote, image, statement (`title`, `body?`, `kicker?`, `credit?`: one big line set low on
the page, sized to fit), cta. Open each HTML file for its field names.
`skills/editor/scripts/preview.py brand` renders every layout in `brand/layouts/` with sample text to
`posts/_preview/out/contact.jpg`.

Requirements: Python 3.9+, Node 22+ (HyperFrames 0.9.13 needs it). ffmpeg optional.

`brand/layouts/layouts.css` holds the CSS for every layout, using only the tokens.

## deck.json

```json
{
  "size": [1080, 1350],
  "seconds": 7,
  "output": "stills|video",
  "slides": [
    { "layout": "cover", "fields": { "kicker": "...", "title": "How I *actually* dial in espresso", "bg": "assets/01-cover.jpg" } },
    { "layout": "point", "fields": { "num": "1/5", "title": "...", "body": "...", "items": ["...", "..."] } }
  ]
}
```
Field paths for `{{img:...}}` are relative to the post folder. `seconds` matters only for video.
Sizes: 1080x1350 (IG portrait carousel, default), 1080x1440 (3:4), 1080x1920 (reel/story), 1080x1080.
