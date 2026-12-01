# Getting started with Content Team

This guide assumes you've never installed anything in Claude before. Follow it top to bottom. It takes about
20-30 minutes the first time, and you only do it once.

---

## What you need before you start

- **A paid Claude plan** (Pro or higher). The free plan doesn't include Claude Code.
- **A computer** running Windows 10/11 or a Mac.
- **About 30 minutes.**
- Ready on your computer (you'll be asked for these during setup, so gather them now):
  - **2-5 things you actually wrote yourself:** old captions, a newsletter, an email, a video transcript.
    Not something AI wrote for you.
  - **5-10 screenshots of posts you love the look of.** From anyone, any niche. Screenshot them on your phone and
    get them onto your computer (email them to yourself, AirDrop, Google Drive, whatever you normally use).
    Put them all in one folder.
  - **2-3 of your own best posts** (screenshots), if you have any.

---

## Step 1: Install the Claude desktop app

1. Go to **claude.ai/download** and download the app for your computer.
2. Install it and open it. Sign in with your Claude account.
3. At the top of the app, click the **Code** tab. This is Claude Code: the version of Claude that can work with
   files on your computer.

## Step 2: Make a folder for your content

Everything the content team makes lives in one folder.

1. Make a new folder somewhere easy to find, for example `Documents/my-content`.
2. In the Code tab, choose that folder as the one to work in (the folder picker at the start of a new session).

Every time you want to work on content, start a session in this same folder.

## Step 3: Install the plugin

A plugin is a pack of skills (instructions Claude follows). This one adds the five content-team roles.

**Easiest way: ask Claude to do it.** In the Code tab, paste this message and press Enter:

> Install the content-team plugin from the GitHub marketplace `cth9191/content-team` for my user, then tell me
> how to check it worked.

Claude will run the install for you. If it asks for permission to run a command, click allow.

**Or do it yourself in a terminal** (Claude Code in a terminal, version 2.1.292 or newer):
```
claude plugin install content-team --marketplace cth9191/content-team
```

**Check it worked:** close and reopen the Claude app (or type `/reload-plugins`), start a session in your content
folder, and type `/content-team` in the message box. You should see a list: `/content-team:setup`,
`/content-team:make`, `/content-team:research` and more. If you don't, see "Troubleshooting" below.

## Step 4: Run setup

In your content folder's session, type:
```
/content-team:setup
```
and press Enter. Claude will interview you. Just answer in normal words. Here's what it covers, so nothing surprises
you:

1. **It checks your computer** for two free programs the kit needs (Python and Node). If they're missing, it walks
   you through installing them. Install them, then close and reopen the Claude app.
2. **The basics:** who you are, your niche, who your posts are for, and what you want people to do after a post
   (for example "comment a word and I'll send you something").
3. **Your voice:** paste the things you wrote. It works out how you sound and checks with you.
4. **Who to watch:** creators you follow or compete with, topics, and communities.
5. **How research gets its data.** You choose:
   - **Browser:** no setup beyond signing in. Claude reads Instagram, X and TikTok in a browser where you're
     signed in. See "Using the browser" below.
   - **API keys:** a few minutes of setup per site, faster and more complete.
   - **Both (recommended):** the free YouTube key, plus the browser for everything else.
6. **Your look:** drop your screenshot folder in when it asks. It builds your fonts, colours and slide layouts from
   them, then shows you sample slides. Tell it what feels wrong; two rounds is normal.
7. **Images (optional):** if you want AI-generated images, it asks for examples of the style. If you only want your
   own photos, say so and it skips this.
8. **A test run of research,** so you can check it's watching the right people.

When it's done, you'll have a `brand` folder. You can open and edit anything in it.

## Using the browser (for browser research)

**In the Claude desktop app:**
1. Press **Ctrl+Shift+B** (Windows) or **Cmd+Shift+B** (Mac). A browser opens on the right side of the app.
2. Click the **⋮** menu in that browser and turn on **Keep cookies**. Without this you'll be signed out every time
   you quit the app.
3. In that browser, go to **instagram.com** and sign in. Then **x.com**. Then **tiktok.com** if you use it.
4. That's it. When research runs, you can watch it read the pages in that browser.

Good to know:
- It only reads. It never likes, follows, comments or messages anyone.
- It keeps each run small (a handful of accounts and searches) so the sites don't mistake it for a bot.
- **Reddit can't be opened in the desktop app's browser.** If Reddit matters to you, use Claude in Chrome (below)
  or skip it.

**In Claude Code in a terminal:** install the **Claude** extension from the Chrome Web Store, then start Claude Code
with `claude --chrome`. It uses your normal Chrome, so make sure you're signed in to the sites there. Reddit works
this way.

## Getting API keys (only if you chose keys or both)

Keys are like passwords that let the research scripts read a site's numbers directly. **Never paste a key into
the chat.** Setup creates a file for them at `~/.content-team/.env` (in your user folder, not your content folder)
and tells you where it is. Open it in any text editor, paste each key after the `=`, and save.

- **YouTube (free, do this one):**
  1. Go to **console.cloud.google.com** and sign in with a Google account.
  2. At the top, create a new project (any name).
  3. In the search bar, type **YouTube Data API v3**, open it and click **Enable**.
  4. Go to **Credentials** > **Create credentials** > **API key**. Copy the key.
  5. Paste it after `YOUTUBE_API_KEY=`.
- **ScrapeCreators (Instagram and TikTok numbers, 10,000 free calls):** sign up at **scrapecreators.com**, copy
  your key, paste it after `SCRAPECREATORS_API_KEY=`.
- **xAI (optional, X when you have no browser, a few cents a run):** **console.x.ai**, create an API key, paste
  it after `XAI_API_KEY=`.

Tell Claude "done" and it checks each key and tells you in plain words what works.

## Step 5: Make your first post

Type:
```
/content-team:make
```
and give it **something real**: notes, a voice memo, a transcript, a link to something you made. A topic on its
own ("write about cold brew") makes the same post everyone else makes. Real material makes a good one.

**Easiest real material:** record a 1-2 minute voice memo on your phone telling the story of something you did or
figured out. Most phones show a transcript of the memo; copy it and paste it in.

Then it runs the team:
1. **Research** finds what's working in your niche right now and suggests angles, with links and numbers.
   **You pick one.**
2. **Copywriter** writes hooks, slides and a caption in your voice. **You OK them.**
3. **Creative Director** plans each slide and asks you for any photos or screenshots it needs.
4. **AI Director** makes images in your style (skipped if you said you only use your own photos).
5. **Editor** renders the slides and shows you a contact sheet. **You give the final OK.**

Your finished files are in `posts/<date>-<name>/out/`: the slides, and `caption.txt` with your caption.
It never posts anything for you.

You can also use one role at a time, for example `/content-team:copywriter` to just write a caption from your notes.

---

## Troubleshooting

**I typed `/content-team` and nothing shows up.**
Close and reopen the Claude app, start a session in your content folder, and try again. Still nothing: ask Claude
"is the content-team plugin installed?" and let it check.

**It says Python (or Node) isn't found, even though I installed it.**
Close and reopen the Claude app completely. On Windows, if Python still isn't found, reinstall it and tick
**"Add python.exe to PATH"** on the first screen.

**Research says I'm not signed in to Instagram/X.**
Open the browser (Ctrl+Shift+B / Cmd+Shift+B), sign in again, and check **Keep cookies** is on in the ⋮ menu.

**Reddit doesn't work.**
The desktop app's browser can't open Reddit. Use Claude in Chrome, or skip Reddit.

**The slides look off.**
Tell it exactly what's wrong ("too much empty space", "headline too small", "doesn't look like my references").
To change your look for good, run `/content-team:setup` and say you want to redo the look.

**What does it cost?**
The plugin is free. Research with the browser or the YouTube key is free. ScrapeCreators gives 10,000 free calls,
then it's paid. xAI costs a few cents per run. AI images cost whatever your image tool charges, and it tells you
before generating.

---

## Words you'll see

- **Claude Code:** the Code tab in the Claude app. Claude working with files on your computer.
- **Plugin:** a pack of skills you install once.
- **Skill:** a set of instructions Claude follows for one job (like "write the copy").
- **API key:** a password that lets a script read a site's data.
- **Contact sheet:** one image showing all your slides side by side.
