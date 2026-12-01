"""Run every research source that brand/watch.json asks for (and has a key for).

  python run_all.py                      # reads ./brand/watch.json, writes ./research/*.json
  python run_all.py --watch brand/watch.json --dir posts/2026-12-01-grinders
  python run_all.py --only youtube,community
  python run_all.py --dir posts/2026-12-01-grinders --query "grinder upgrade" --query "espresso grinder"

Writes <dir>/research/<source>.json (youtube, instagram, tiktok, x, community)
and prints a short plain-text summary: items per source and the top 3 with links.
Sources run in parallel. A source with no config is skipped quietly; a source
with config but no key says which key is missing.

--query "<subject>" (repeatable) is the per-post mode: it searches for the post's
subject instead of the watch list's topics (YouTube search, X topic, Reddit search
inside the watched subreddits + HN), while every other watch.json setting still
applies (subs_min, min_median, min_ratio, days, max, exclude, subreddits, the
Instagram/TikTok handles). Watched YouTube channels, X accounts and youtube.queries /
x.topics / hn.queries are left out in this mode.

Run it from the project folder: --watch and --dir are relative to the current
folder; the source scripts are found next to this file, so the script itself can
live anywhere. Every watch.json knob is listed in README.md next to this file.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import common

HERE = Path(__file__).resolve().parent
ORDER = ["youtube", "instagram", "tiktok", "x", "community"]
KEYS = {"youtube": "YOUTUBE_API_KEY", "instagram": "SCRAPECREATORS_API_KEY",
        "tiktok": "SCRAPECREATORS_API_KEY", "x": "XAI_API_KEY", "community": None}


def strs(value) -> list:
    if isinstance(value, str):
        value = [value]
    return [str(v).strip() for v in (value or []) if str(v).strip()]


def knobs(section: dict, allowed: tuple) -> list:
    args = []
    for name in allowed:
        if section.get(name) is not None:
            args += ["--" + name.replace("_", "-"), str(section[name])]
    return args


YT_KNOBS = ("days", "subs_min", "subs_max", "min_ratio", "max", "min_median", "language",
           "paid_like_rate", "paid_min_views", "paid_subs_x", "paid_subs_like_rate")


def with_days(args: list, days) -> list:
    """Replace (or add) --days in an argument list."""
    if days is None:
        return args
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--days":
            skip = True
            continue
        out.append(a)
    return out + ["--days", f"{days:g}"]


def plan(watch: dict, queries: list | None = None, days: float | None = None) -> dict:
    """source -> argument list (without --out), only for sources with something to run.

    queries: per-post mode (run_all --query). They replace the watch list's topics:
    YouTube search, X topics and Reddit/HN search use them; channels, accounts and the
    watch.json query/topic lists are left out. Every knob (filters, excludes,
    subreddits, Instagram/TikTok handles) still comes from watch.json.
    days: overrides every source's days (run_all --days)."""
    queries = strs(queries)
    jobs: dict = {}
    yt = watch.get("youtube") or {}
    yq = queries or strs(yt.get("queries"))
    ych = [] if queries else strs(yt.get("channels"))
    if yq or ych:
        a = []
        for q in yq:
            a += ["--query", q]
        for c in ych:
            a += ["--channel", c]
        for c in strs(yt.get("exclude")):
            a += ["--exclude-channel", c]
        a += knobs(yt, YT_KNOBS)
        if yt.get("paid_flag") is False:
            a += ["--no-paid-flag"]
        jobs["youtube"] = a
    for src in ("instagram", "tiktok"):
        sec = watch.get(src) or {}
        if strs(sec.get("handles")):
            a = []
            for h in strs(sec.get("handles")):
                a += ["--handle", h]
            jobs[src] = a + knobs(sec, ("days", "min_ratio"))
    x = watch.get("x") or {}
    xt = queries or strs(x.get("topics"))
    xacc = [] if queries else strs(x.get("accounts"))
    if xt or xacc:
        a = []
        for t in xt:
            a += ["--topic", t]
        for acc in xacc:
            a += ["--account", acc]
        x_lang = x.get("language") or yt.get("language")  # one language knob unless x sets its own
        jobs["x"] = a + knobs(x, ("days", "max")) + (["--language", str(x_lang)] if x_lang else [])
    rd = watch.get("reddit") or {}
    hn = watch.get("hn") or {}
    if strs(rd.get("subreddits")) or strs(hn.get("queries")) or queries:
        a = []
        for s in strs(rd.get("subreddits")):
            a += ["--subreddit", s]
        if queries:
            for q in queries:  # searches inside the subreddits (all of Reddit if none) and HN
                a += ["--query", q]
        else:
            for q in strs(hn.get("queries")):
                a += ["--hn-query", q]
        days_c = rd.get("days") or hn.get("days")
        if days_c:
            a += ["--days", str(days_c)]
        if rd.get("max") or hn.get("max"):
            a += ["--max", str(rd.get("max") or hn.get("max"))]
        jobs["community"] = a
    if days is not None:
        jobs = {k: with_days(v, days) for k, v in jobs.items()}
    return jobs


def run_one(source: str, args: list, out: Path) -> dict:
    cmd = [sys.executable, str(HERE / f"{source}.py")] + args + ["--out", str(out)]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=600, env=env)
    except subprocess.TimeoutExpired:
        return {"error": "timed out after 10 minutes"}
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-3:]
        return {"error": f"exit {proc.returncode}: " + " | ".join(tail)}
    try:
        return json.loads(out.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        try:
            return json.loads(proc.stdout)
        except ValueError:
            return {"error": "no JSON output"}


def label(item: dict) -> str:
    if item.get("ratio") is not None:
        return f"{item['ratio']:.1f}x"
    m = item.get("metrics") or {}
    if item.get("source") in ("reddit", "hn"):
        return f"{item['source']} {m.get('likes') or 0} pts"
    return f"{m.get('likes') or 0} likes"


def main() -> int:
    common.force_utf8()
    ap = argparse.ArgumentParser(description="Run all research sources from brand/watch.json.")
    ap.add_argument("--watch", default=os.path.join("brand", "watch.json"),
                    help="watch file (default: brand/watch.json under the current folder)")
    ap.add_argument("--dir", "--out-dir", dest="dir", default=".",
                    help="folder that gets research/<source>.json (default: the current folder)")
    ap.add_argument("--only", default="", help="comma list to limit sources, e.g. youtube,community")
    ap.add_argument("--query", action="append", default=[],
                    help="per-post mode: search this subject on every source instead of the watch "
                         "list's topics, keeping all watch.json filters (repeatable)")
    ap.add_argument("--days", type=float, default=None, help="look back this many days on every source")
    args = ap.parse_args()
    if args.days is not None and args.days <= 0:
        ap.error("--days must be positive")

    watch_path = Path(args.watch).resolve()
    try:
        watch = json.loads(watch_path.read_text(encoding="utf-8-sig"))
        if not isinstance(watch, dict):
            raise ValueError("top level must be an object")
    except FileNotFoundError:
        print(f"No watch file at {watch_path}. Run the setup skill first, or pass --watch <path>.")
        return 2
    except (OSError, ValueError) as e:
        print(f"Could not read {watch_path}: {e}")
        return 2

    only = {s.strip().lower() for s in args.only.split(",") if s.strip()}
    if "reddit" in only or "hn" in only:
        only.add("community")
    bad = only - set(ORDER) - {"reddit", "hn"}
    if bad:
        print(f"Unknown source(s) in --only: {', '.join(sorted(bad))}. Use: {', '.join(ORDER)}")
        return 2

    queries = strs(args.query)
    jobs = plan(watch, queries, args.days)
    out_dir = (Path(args.dir) / "research").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"Research for: {watch.get('niche') or '(no niche set)'}  ->  {out_dir}"]
    if queries:
        lines.append("Per-post search: " + ", ".join(f'"{q}"' for q in queries)
                     + " (watch.json filters, excludes, subreddits and handles still apply)")
    runnable: dict = {}
    for src in ORDER:
        if only and src not in only:
            continue
        if src not in jobs:
            why = ("no handles in watch.json (these sources follow accounts, not searches)"
                   if queries and src in ("instagram", "tiktok") else "nothing to watch in watch.json")
            lines.append(f"{src:<10} skipped: {why}")
            continue
        key = KEYS[src]
        if key and not common.get_key(key):
            lines.append(f"{src:<10} skipped: {key} is not set (add it to ~/.content-team/.env)")
            continue
        runnable[src] = jobs[src]

    results: dict = {}
    with ThreadPoolExecutor(max_workers=max(1, len(runnable))) as pool:
        futures = {src: pool.submit(run_one, src, a, out_dir / f"{src}.json")
                   for src, a in runnable.items()}
        for src, fut in futures.items():
            try:
                results[src] = fut.result()
            except Exception as e:  # never let one source sink the run
                results[src] = {"error": f"{type(e).__name__}: {e}"}

    for src in ORDER:
        if src not in results:
            continue
        res = results[src]
        if res.get("error"):
            lines.append(f"{src:<10} failed: {res['error']}")
            continue
        items = res.get("items") or []
        lines.append(f"{src:<10} {len(items)} item(s)  ->  research/{src}.json")
        for i, item in enumerate(items[:3], 1):
            title = common.first_line(item.get("title") or item.get("text") or "", 70)
            flag = f"  [{item['flag']}]" if item.get("flag") else ""
            lines.append(f"  {i}. {label(item):<12} {item.get('author', '')}: {title}{flag}")
            lines.append(f"     {item.get('url', '')}")
        for note in (res.get("notes") or [])[:8]:
            lines.append(f"  - {note}")

    own = (watch.get("instagram") or {}).get("own")
    if own and (not only or "instagram" in only):
        lines.append(f"(instagram.own @{common.clean_handle(own)} is not scanned here; add it to handles to include it)")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
