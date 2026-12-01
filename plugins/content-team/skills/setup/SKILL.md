---
name: setup
description: First-time setup for the content team. Interviews the creator and builds their brand folder - brand.md (who they are, audience, offer, voice rules), voice samples, a watch list for research, their look (fonts, colours, slide layouts) built from posts they love, and a locked image style. Use when someone types /content-team:setup, says "set up my content team", "onboard me", "update my brand", or when any other content-team skill finds no brand/brand.md in the project folder.
---

# Setup: build the brand folder

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder (Claude Code fills it in). `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md` defines every file format. Run everything from the creator's project folder, and call scripts by full path, in quotes: `python "${CLAUDE_PLUGIN_ROOT}/skills/<skill>/scripts/<script>.py"`.

Every other role reads `brand/`. If it is thin, every post will be generic. This interview is the most important
step in the kit, so do it properly: real samples, real references, nothing invented.

File formats are defined in `CONTRACTS.md`. Read it first.
The brand template is `${CLAUDE_SKILL_DIR}/brand-template.md`.

## Before you start

- Work in the folder the user opened Claude Code in. Everything goes under `./brand/`.
- If `brand/brand.md` already exists, ask which part they want to redo (voice, watch list, look, image style, keys)
  and run only that step. Never overwrite their files without saying what changes.
- Tell them up front: about 10-15 minutes, and they should have ready (1) a few things they actually wrote,
  (2) 5-10 screenshots of posts they love the look of, (3) optionally some images in the style they want generated.

**Check their computer first.** Run `python --version` (or `python3 --version`) and `node --version`. The kit needs
Python 3.9 or newer and Node 22 or newer. If either is missing or too old, stop and walk them through installing it
before anything else, one step at a time:
- Python: python.org/downloads, the big yellow button. On Windows, tick **"Add python.exe to PATH"** on the first
  screen of the installer. On a Mac, the installer from python.org is fine.
- Node: nodejs.org, the **LTS** button (version 22 or newer), install with the defaults.
- Then they close and reopen the Claude app (or the terminal) so it sees the new programs, and you check again.
On Windows you can offer to run `winget install Python.Python.3.12` and `winget install OpenJS.NodeJS.LTS` for them
instead, if winget is there.

Ask in small batches, in plain words. One message per step. Wait for the answer.

## Step 1: Basics

Ask, in one message:
1. Name / handle, and which platforms they post on.
2. Their niche in one sentence, and who it is for (be specific: "people who just bought their first espresso machine",
   not "coffee lovers").
3. What they want a post to make people do: comment a keyword to get something, click a link, follow, buy.
   If a keyword: what do they send?
4. What they actually know or do that others in the niche don't. (This is what posts get made from.)

Write the Basics, Audience, Offer and Edge sections of `brand/brand.md` from the template.

## Step 2: Voice

Ask for 2-5 things they really wrote or said: captions, a newsletter, an email, a video transcript. Not something
an AI wrote for them. If they have nothing, ask them to talk for a minute about why they started (they can dictate)
and use that.

Save each to `brand/voice/<n>-<what>.md` exactly as given. Then read them and write the Voice section:
- how long their sentences are, how they open, how they address the reader
- words and phrases they really use (quote them)
- what they never do (no exclamation marks? never "game-changer"?)
- reading level and tone in a few words
- a short banned list: their own dislikes plus the usual AI tells (delve, unlock, game-changer, elevate,
  in today's fast-paced world, it's not just X it's Y, em dashes as a crutch)

Show them the Voice section in 5-8 lines and ask "does this sound like you?" Fix what they correct.

## Step 3: Watch list

Ask for 3-8 creators they watch or compete with (any platform, handles or links), 2-4 topics they'd search,
and any subreddits or communities where their audience hangs out.

Write `brand/watch.json` (schema in CONTRACTS.md). Their topics go in `youtube.queries` and `x.topics`. Put each
handle under the platform it belongs to. A YouTube
channel goes in `youtube.channels`, an Instagram account in `instagram.handles`, and so on. Their own Instagram
handle goes in `instagram.own`.

## Step 4: How research gets its data

Research can read the platforms in two ways. Explain both in plain words and let them pick. Assume they have never
done either before.

**Browser (no keys, nothing to set up beyond signing in).** You read Instagram, X, TikTok and YouTube in a browser
they're signed in to, like they would. Best for X (its own search finds the posts that really took off). Slower,
and kept light so it never looks like a bot.
- In the Claude desktop app: the built-in browser. Tell them, step by step:
  1. Press Ctrl+Shift+B (Windows) or Cmd+Shift+B (Mac). A browser opens on the right.
  2. Click the ⋮ menu in that browser and turn on **Keep cookies**, or they'll be signed out every time they quit.
  3. In that browser, go to instagram.com and sign in. Then x.com, then tiktok.com if they use it.
  4. Say "done".
  Reddit can't be opened in this browser; say so.
- In Claude Code in a terminal: Claude in Chrome. They install the "Claude" extension from the Chrome Web Store,
  restart with `claude --chrome`, and make sure they're signed in to those sites in Chrome. Reddit works there.
- Check you can see each site signed in before you move on (open it, look for their avatar or handle). If a site
  asks you to approve it, wait for them to approve.

**API keys (faster, more complete, a few minutes of setup each).**
- YouTube: free. Strongly recommended even in browser mode. Walk them through it: console.cloud.google.com, make a
  project, search "YouTube Data API v3", Enable, then Credentials > Create credentials > API key, copy it.
- ScrapeCreators: Instagram and TikTok numbers, 10,000 free calls (scrapecreators.com, sign in, copy the key).
- xAI: optional, a few cents a run, for X when there's no browser (console.x.ai, create an API key).
Keys never go in the chat or the project folder. Create `~/.content-team/.env` with these lines empty, open it for
them (or tell them the exact path), and have them paste each key after its `=` and save:
```
YOUTUBE_API_KEY=
SCRAPECREATORS_API_KEY=
XAI_API_KEY=
```
When they say done, run `python "${CLAUDE_PLUGIN_ROOT}/skills/research/scripts/doctor.py"` and show the result in
plain words (what works, what's missing).

**What to recommend:** both. The free YouTube key plus the browser for everything else. That's the best research for
zero money. Browser only is fine if they don't want to touch keys. Keys only is right if they research a lot.

Write their choice in brand.md under Tools: `Research mode: browser | api | both`, which browser, which sites they're
signed in to, and which keys work.

## Step 5: The look

This decides whether their posts look designed or templated. Do not guess a look from their niche.

1. Ask for 5-10 screenshots of posts they love the look of. Any creator, any niche. Plus 2-3 of their own posts
   they think look best, if they have any. They can drop files in `brand/refs/layout/` or paste them.
2. Look at every image. Write the Look section of brand.md:
   - palette: background, text, accent, with hex values you measure or estimate from the images
   - type: serif or sans, weight, case, how big the headline is against the slide, any signature treatment
   - layout: where text sits, how much is on a slide, how images are used (full-bleed, framed, cut-out), the
     recurring parts (page numbers, handle, progress, notes in the margin)
   - what to avoid: anything they said they dislike
   Take the principles, not someone else's identity. Never copy a creator's logo, mascot or signature lettering.
3. Fonts: pick the closest open-licence fonts (Google Fonts). Download the woff2 files into `brand/fonts/`
   (Fontsource on jsDelivr works: `https://cdn.jsdelivr.net/fontsource/fonts/<id>@latest/latin-<weight>-normal.woff2`).
   If they own a font file and want it, they can drop it in `brand/fonts/`.
4. Copy the starter `tokens.css`, `fonts/` and `layouts/` from `${CLAUDE_PLUGIN_ROOT}/skills/editor/starter/` into `brand/`.
   Rewrite `brand/tokens.css` with their palette and fonts (format in CONTRACTS.md); remove starter fonts they
   don't use.
5. Restyle `brand/layouts/layouts.css` and the layout HTML to match the Look. Change structure where their references clearly do
   something different (text at the bottom, numbered steps, a framed card, etc.). Add a layout if their references
   have a recurring slide type the starter set lacks. Keep the layout contract (CONTRACTS.md).
6. Preview: `python "${CLAUDE_PLUGIN_ROOT}/skills/editor/scripts/preview.py" brand` renders every layout in `brand/layouts/` with
   sample text to `posts/_preview/out/contact.jpg`. Read it yourself first and fix anything off (it also reports
   overflow, broken words and sparse slides). Then show them the contact sheet next to one of their references and
   ask what feels wrong. Two rounds is normal.

## Step 6: Image style (only if they want generated images or video)

Check which tools this session has for making images or video (MCP tools with names like `generate_image`,
`generate_video`, or a connected service such as Higgsfield). Write what exists in the Tools section of brand.md.
If none, say the AI Director will write prompts they can paste into any image tool, and skip ahead.
If they don't want generated images at all (real photos only), write `Image style: none` in brand.md and skip
this step. The AI Director then stays out of every post.

Otherwise ask for 3-10 images in the style they want generated: photo or 3D or illustration, the mood, a recurring
character if they want one. They go in `brand/refs/style/`. Then run the AI Director's setup mode (the ai-director
skill, "Setup mode") to write `brand/style.md` and make 2 test images for them to approve.

## Step 7: Test the watch list

Run research once: `python "${CLAUDE_PLUGIN_ROOT}/skills/research/scripts/run_all.py" --dir posts/_setup-test`. Show the top few
items per source. Ask: are these the right people and topics? Remove what is off-niche from watch.json, add what
is missing. Brand channels that keep showing up with ads go in `youtube.exclude`; if tiny channels flood the results,
raise `youtube.subs_min`. This is the difference between a useful Research role and a noisy one.

## Done

Finish brand.md (every section filled or marked "none"), then tell them in a few lines:
- what is in `brand/` and that they can edit any of it by hand
- how to make a post: `/content-team:make` plus something real to make it from (notes, a transcript, a voice memo,
  a link to something they made). Topics alone make generic posts; real material makes good ones.
- start small: the Copywriter on its own (`/content-team:copywriter`) is already useful.

