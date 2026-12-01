# Research in the browser (no API keys)

Use this when `brand/brand.md` says **Research mode: browser** or **both**, for every platform that has no key.
You read the platforms the way the creator would, in a browser they're signed in to, write down what you see, and
`record.py` turns your notes into the same JSON the API scripts make. Everything after that (research.md, angles,
receipts) is unchanged.

## Which browser

- **Claude desktop app:** the built-in browser pane (tools named `Claude_Browser`). The creator opens it with
  Ctrl+Shift+B (Windows) or Cmd+Shift+B (Mac). It only stays signed in if **Keep cookies** is on in the pane's ⋮ menu.
- **Claude Code in a terminal:** Claude in Chrome (tools named `claude-in-chrome`), which is their real Chrome with
  their real sign-ins. Started with `claude --chrome`, or `/chrome` inside a session.
- Neither available: say so, and fall back to the API scripts for whatever has keys, plus web search.

Before the first page, check you can see it signed in (their avatar or handle on the page). If you land on a login
wall, stop and ask them to sign in in that browser, then carry on. Never type their password yourself.

## Be light

This runs on the creator's own accounts. Keep each run small so the platforms never see it as a bot:
at most about 8 accounts and 4 searches per run, no more than ~60 page loads, a normal pace (let each page finish),
never like, follow, comment or DM anything. Reading only.

## Write notes as you go

Append one JSON object per line to `<dir>/research/notes-<source>.jsonl`:
```
{"url": "...", "author": "@handle", "title": "first line", "published": "2026-11-28 or 3d", "format": "carousel",
 "metrics": {"views": "270K", "likes": "1,640", "comments": "26", "shares": "57"}, "text": "caption, trimmed"}
```
Copy numbers exactly as the page shows them ("1.2K" is fine, record.py parses it). Leave out what the page doesn't
show; never guess a number. Posts you open only to learn an account's normal numbers get `"kind": "baseline"`.
Then:
```
python "${CLAUDE_PLUGIN_ROOT}/skills/research/scripts/record.py" --source <source> --in <dir>/research/notes-<source>.jsonl --out <dir>/research/<source>.json
```

## X

Use X's own search; it's far better than any API we have. Build the URL:
`https://x.com/search?q=<query>&f=top` where the query uses X's operators, for example
`"claude code" min_faves:300 lang:en since:2026-11-24`.
- `min_faves:N` keeps posts with at least N likes. Start around 300 for a big niche, 50 for a small one; lower it
  if nothing comes back.
- `since:` = today minus the watch window (`x.days`, default 7). `lang:en` unless the creator posts in another language.
- One search per topic in `x.topics`. For `x.accounts`, use `from:<handle>` with a lower `min_faves`.

Each post's action bar has a label with the real counts ("26 replies, 57 reposts, 1640 likes, 2378 bookmarks,
269858 views"). Reading it with a small script on the page is fastest:
```js
[...document.querySelectorAll('article')].map(a => ({
  link: [...a.querySelectorAll('a[href*="/status/"]')].map(x => x.getAttribute('href')).find(h => /status\/\d+$/.test(h)),
  time: a.querySelector('time')?.getAttribute('datetime'),
  stats: a.querySelector('[role="group"]')?.getAttribute('aria-label'),
  text: a.querySelector('[data-testid="tweetText"]')?.innerText.slice(0, 300)
}))
```
If the page structure has changed and that returns nothing, read the page text instead. Posts with no link or time
are ads: skip them. Scroll once or twice for more. Bookmarks matter: a post with more bookmarks than likes is a
"save this" post, which tells you what the audience wants to keep.

## Instagram

For each handle in `instagram.handles`:
1. Open `https://www.instagram.com/<handle>/` and collect the links of the latest ~12 posts (`/p/` and `/reel/`).
   The first 1-3 are often pinned and months older than the rest: leave pinned posts out entirely (they're old
   hits and would inflate the account's normal).
2. Open each post. Read likes, comments and the date.
   Fast way: the post page's description meta tag reads "457 likes, 359 comments - handle on November 25, 2026: ...".
   Many accounts hide likes. Then the meta tag has no numbers; read the action bar under the post instead: it shows
   `<comments> | <reposts>` (e.g. "4K | 27"). The comment count is the number to use, and it's the one that matters
   for "comment KEYWORD" posts anyway.
   Keep the caption's last lines in `text`: that's where "Comment TEAM and I'll send you..." usually sits, and
   record.py needs it to tag comment-gated posts.
3. Format: `/reel/` = reel; a post with more than one slide = carousel; otherwise image.

All of an account's posts go in the notes (they are its baseline), so record.py can say which ones beat its normal.
Hashtag and explore pages are noisy; skip them unless the creator asks.

## TikTok

Open `https://www.tiktok.com/@<handle>`. The grid shows each video's view count; open the top few to read likes and
comments. Record every visible video so the baseline is real.

## YouTube

Prefer the API script (a free key, and much more complete). Without a key: open
`https://www.youtube.com/results?search_query=<query>&sp=EgQIBBAB` (this week, videos), note the views of the top
results, then open each candidate's channel `/videos` tab and note ~10 recent view counts as baseline rows.
This is slow; keep it to 2 queries.

## Reddit

The desktop app's built-in browser can't open Reddit (blocked there). Claude in Chrome can. Open
`https://www.reddit.com/r/<sub>/top/?t=week` and record title, score (as likes), comments and link for the top ~15.
Read the titles for questions and complaints; that's the gold, more than the scores. If neither browser can open
Reddit, note it as a gap.

## Hacker News

No key and no blocking: use `community.py` as normal.
