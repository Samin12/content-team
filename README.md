<div align="center">

# Content Team (Samin's Pixel-Pal × HyperEdit Fork)

**A five-role content team for Claude Code — forked from `cth9191/content-team` and upgraded with Samin's Pixel-Pal 8-bit mascot system (`Samin12/pixel-pal-carousel`) and locked HyperEdit Reels look (`Samin12/hyperedit-reels`).**

- **Fonts & Canvas:** `Source Serif 4 Bold` (filled clay `#D97757` highlight blocks + hero cover) + `Schibsted Grotesk` on ivory drafting paper (`#EFEDE5` with 36px/180px grid), white floating cards with clay selection handles + `Claude` cursor tag.
- **Cute 8-Bit Claude Pixel-Pal Mascots:** 8 transparent pixel-art poses (`plugins/content-team/skills/editor/starter/mascots/pal-*.png`) with speech bubbles guiding readers slide-by-slide.
- **Actionable + Mandatory Final CTA:** Easy-to-follow step cards, pale-clay tip-boxes, and an `agent-cta` closing slide ("Send this to your agent + Comment `<KEYWORD>` to get the guide").

Research finds what's working in your niche right now. A copywriter writes in your voice. A creative director and an
AI director work from references *you* picked. An editor renders the finished carousel. All five share one brand file.

[Get started](GETTING-STARTED.md) · [How it works](#how-it-works) · [The five roles](#the-five-roles) · [Research](#research-with-or-without-api-keys) · [Files](plugins/content-team/CONTRACTS.md)

<img src="docs/content-team.png" alt="The five roles: Research, Copywriter, Creative Director, AI Director and Editor, in order from your notes to a finished post, all reading one brand file" width="900">

</div>

---

## Why this exists

Most "AI content team" setups are five prompts with job titles. You give them a topic and get back the same post
everyone else made.

This kit works the other way round:

- **It starts from your material.** A voice memo, notes, a transcript, something you built. The copywriter won't
  write from a bare topic; it asks what you actually did or found out first.
- **Nothing is made up.** Every claim on a slide is traced to your material, your own past writing, or a research
  receipt with a link. No invented numbers.
- **It looks like you.** Your fonts, colours and slide layouts are built once from posts *you* chose. After that,
  only the content changes.
- **The research is real.** It shows you which posts beat their creator's normal numbers this week, with links,
  and explains why they worked.
- **A stranger checks it.** Before anything is designed, a fresh agent that has never seen your notes reads the
  slides cold and reports where it got lost.

## Install

**New to Claude Code?** Follow **[GETTING-STARTED.md](GETTING-STARTED.md)**. It covers everything from downloading
the app to your first post, step by step.

Already set up? In Claude Code:

```
/plugin install content-team --marketplace cth9191/content-team
```

Older versions: `/plugin marketplace add cth9191/content-team`, then `/plugin install content-team`.
Or just ask Claude: *"Install the content-team plugin from the cth9191/content-team marketplace."*

Requires a paid Claude plan, **Python 3.9+** and **Node 22+**. Setup checks for both and walks you through
installing them if they're missing.

## Quick start

```
/content-team:setup      # once, about 15 minutes: your voice, your look, who to watch, how research gets data
/content-team:make       # every post: give it something real and it runs the whole team
```

## How it works

```mermaid
flowchart LR
    S["Your material<br/>notes · memo · transcript"] --> R
    B[("brand/<br/>voice · look · watch list")] -.-> R & C & D & A & E
    R["1 · Research<br/>what's working, with receipts"] -->|you pick an angle| C
    C["2 · Copywriter<br/>hooks · slides · caption"] -->|you OK the copy| D
    D["3 · Creative Director<br/>layout per slide"] --> A
    A["4 · AI Director<br/>images in your style"] --> E
    E["5 · Editor<br/>renders + checks"] -->|you OK the slides| O["out/<br/>slides + caption"]
```

It stops for your OK three times: the angle, the copy and the final slides. Each role is its own skill, so you can
run any one alone. Starting with just the brand file and the copywriter already changes a lot.

## The five roles

| | Role | What it does | What makes it good |
|---|---|---|---|
| 🔎 | **Research** | Finds outlier posts on YouTube, Instagram, TikTok and X, and the questions people keep asking on Reddit and Hacker News. Returns 3-5 angles. | Each post is compared with that creator's own normal, so a small account's breakout counts. It filters out ads, bought views and posts in other languages. Every angle comes with links and real numbers. |
| ✍️ | **Copywriter** | Scored hooks, slide text, a short-form script and a caption. | Hook method based on Kallaway's framework. Every claim is traced to its source. A voice pass checks it against your real writing, then a cold reader checks it. |
| 🎨 | **Creative Director** | Picks a layout for every slide and the right visual for each one. | It only works inside the look built from *your* references. It prefers real screenshots and photos, varies the rhythm, and has a type-only fallback while you're still getting photos. |
| 🖼️ | **AI Director** | Generates images and short clips with whatever image tool you have connected. | One style is locked from images you chose, and it checks every result by eye. It stays out completely if you only want real photos. |
| 🎬 | **Editor** | Builds the post in code and renders PNG slides or 7-second video slides with [HyperFrames](https://github.com/heygen-com/hyperframes). | Overflowing text, words broken mid-line and half-empty slides are caught before render. It also makes a contact sheet. |

## Research, with or without API keys

Setup asks how research should read the platforms. You pick:

| Mode | Setup | Best for |
|---|---|---|
| **Browser** | None. Sign in to Instagram, X and TikTok in Claude's built-in browser (desktop app), or use Claude in Chrome. | People who never want to touch a key. X is best here, because its own search with `min_faves:` finds the posts that really took off. |
| **API keys** | A few minutes per site. YouTube is free, ScrapeCreators gives 10,000 free calls for Instagram and TikTok, and xAI is a few cents a run. | Volume. Faster and more complete. |
| **Both** *(recommended)* | The free YouTube key, plus the browser for everything else. | The best research for $0. |

The browser mode only reads. It never likes, follows or messages anyone, and each run stays small so platforms
don't mistake it for a bot.

<details>
<summary><b>What a research report looks like</b></summary>

```
## What's working
| Post                                        | Who        | Format   | Numbers                  | Ratio | Why it worked                    |
| Does Claude Code sabotage AI research?      | @Xinya16   | thread   | 3,840 likes · 631K views | —     | A question with a test behind it |
| Most people use Claude as one chat that...  | @ohneis652 | carousel | 4K comments              | 8.8x  | Comment-gated freebie (TEAM)     |
| People are using Claude for WILD things     | NextWork   | long     | 634K views               | 744x  | List of real uses, curiosity     |

## Angles for you
### 1. <working title>
- Why now: <links + ratios>
- Why you: <your edge, from brand.md>
- Hook direction: <pattern + a rough line>
```
</details>

## What you get after setup

```
brand/
  brand.md        who you are, audience, offer, voice rules, look, research mode
  watch.json      who and what research watches (with filters)
  voice/          your real writing samples
  refs/           posts you love (layout) and images you love (style)
  tokens.css      your colours and fonts
  layouts/        your slide layouts
posts/<date>-<slug>/
  source.md → research.md → facts.md → copy.md → plan.md → deck.json → out/
```

Every step leaves a plain file you can read and edit. Change something by hand and the next step picks it up.

## Cost

| | |
|---|---|
| The plugin | Free, MIT licensed |
| Research in the browser | Free |
| YouTube key | Free (10,000 units a day; a run uses about 150-500) |
| ScrapeCreators | 10,000 free calls, then paid |
| xAI (X without a browser) | A few cents per run |
| AI images | Whatever your image tool charges. It tells you the count first. |

## FAQ

**Are these real agents?** They're skills: sets of instructions Claude follows for each job. What makes them a team
is the shared brand folder and the files they hand each other. The one role that benefits from a separate agent
(the cold reader) gets one.

**Does it post for me?** No. It never posts anything. You get the slides and the caption.

**Can I use only part of it?** Yes. `/content-team:copywriter`, `/content-team:research` and the other roles all
work on their own.

**What if my slides look off?** Tell it what's wrong in plain words. To change your look for good, run
`/content-team:setup` and redo the look step.

## Credits

Hook method based on **Kallaway's** hook framework (written here in our own words; go watch his videos).
Rendering by **[HyperFrames](https://github.com/heygen-com/hyperframes)**. Animation by **GSAP** (licence in
`skills/editor/vendor`). Starter fonts: Instrument Serif and Instrument Sans (OFL).

MIT © Chase AI
