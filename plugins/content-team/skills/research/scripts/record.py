"""Browser research: turn what Claude wrote down while reading a platform in the
browser into the same research JSON the API scripts make (CONTRACTS.md), so the
rest of the pipeline doesn't change. For creators with no API keys. No network.

  python record.py --source instagram --in notes.jsonl --out research/instagram.json
  python record.py --source x --in x-notes.jsonl --out research/x.json

notes.jsonl: one JSON object per line (blank lines and lines starting with # are ignored):
  {"url": "https://www.instagram.com/reel/ABC/", "author": "@someone", "title": "first line",
   "published": "3d", "format": "reel",
   "metrics": {"views": "1.2M", "likes": "48.1K", "comments": "3,900", "shares": null},
   "text": "the caption", "kind": "baseline"}
  - metrics may be numbers or what the page shows: "1.2K", "3,900", "2.1M", "48.1K likes".
    Missing or null = not seen. (Top-level "views"/"likes"/... work too.)
  - published: ISO, "Nov 28", "Nov 28, 2026", "11/28/2026", or relative ("3d", "5h", "2w",
    "1mo", "2 weeks ago", "yesterday"). Normalised to ISO from today's date; the raw text is
    kept in "published_raw".
  - "kind": "baseline" = a post collected only to learn the account's normal. It counts in
    that author's medians but is not reported. Anything else (or no kind) is reported.

Scoring (instagram, tiktok, youtube): per author, the median of that author's OTHER
recorded posts (items and baselines) for likes and comments, plus views on
youtube/tiktok/instagram. ratio = the largest per-metric ratio, "ratio_by" names it
(a comments ratio needs 10+ comments). An author with fewer than 4 recorded posts gets
ratio null and the note "baseline too small". Items under --min-ratio are dropped;
null-ratio items are kept and sorted last.
x and reddit: no per-author baseline; ratio null, sorted by likes + comments (x) or
score/likes (reddit).
Captions that ask people to comment a word get "comment_gate": true.

Bad lines are reported with their line number and skipped; the script never crashes
on input. Exit 2 only for bad arguments or an unreadable --in file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from datetime import timedelta
from pathlib import Path

import common

SOURCES = ("instagram", "tiktok", "x", "reddit", "youtube")
FORMATS = {"long", "short", "reel", "carousel", "image", "post", "thread", "link"}
METRICS = ("views", "likes", "comments", "shares")
SCORE_METRICS = {"instagram": ("likes", "comments", "views"),
                 "tiktok": ("likes", "comments", "views"),
                 "youtube": ("views", "likes", "comments")}
MIN_POSTS = 4          # an author needs this many recorded posts for a baseline
MAX_LINE_NOTES = 25    # stop listing individual line problems after this many


def default_format(source: str, url: str) -> str:
    u = (url or "").lower()
    if source == "youtube":
        return "short" if "/shorts/" in u else "long"
    if source == "tiktok":
        return "short"
    if source == "instagram":
        return "reel" if "/reel" in u else "post"
    return "post"


def author_from_url(source: str, url: str) -> str:
    """tiktok.com/@name/video/1, x.com/name/status/1, reddit.com/user/name -> name."""
    try:
        parts = [p for p in urllib.parse.urlsplit(url).path.split("/") if p]
    except ValueError:
        return ""
    if source == "tiktok" and parts and parts[0].startswith("@"):
        return parts[0][1:]
    if source == "x" and len(parts) >= 3 and parts[1] in ("status", "statuses"):
        return parts[0]
    if source == "youtube" and parts and parts[0].startswith("@"):
        return parts[0][1:]
    return ""


def author_key(source: str, author: str) -> str:
    a = author.strip()
    if source in ("instagram", "tiktok", "x"):
        a = common.clean_handle(a)
    return " ".join(a.lower().split())


def show_author(source: str, author: str) -> str:
    a = author.strip()
    if source in ("instagram", "tiktok", "x"):
        return "@" + common.clean_handle(a)
    if source == "reddit":
        a = re.sub(r"^/?u/", "", a)
        return "u/" + a if a else ""
    return a


def parse_line(source: str, n: int, raw: str, now, problems: list) -> dict | None:
    """One notes line -> a contract item plus private keys, or None (problem noted)."""
    try:
        obj = json.loads(raw)
    except ValueError as e:
        problems.append(f"line {n}: not valid JSON ({e.msg} at column {e.colno}); skipped")
        return None
    if not isinstance(obj, dict):
        problems.append(f"line {n}: expected a JSON object {{...}}, got {type(obj).__name__}; skipped")
        return None
    kind = str(obj.get("kind") or "item").strip().lower()
    if kind not in ("item", "baseline"):
        problems.append(f"line {n}: kind {obj.get('kind')!r} is not \"baseline\"; treated as a reported item")
        kind = "item"
    url = str(obj.get("url") or "").strip()
    if url and not re.match(r"^https?://", url, re.I):
        if "." in url.split("/")[0]:
            url = "https://" + url
        else:
            problems.append(f"line {n}: url {url!r} is not a web link; skipped")
            return None
    if not url and kind == "item":
        problems.append(f"line {n}: no url (every reported item needs its link); skipped")
        return None
    author = str(obj.get("author") or "").strip() or author_from_url(source, url)
    if not author and source in SCORE_METRICS:
        problems.append(f"line {n}: no author (needed to compare against the account's normal); skipped")
        return None

    raw_metrics = obj.get("metrics")
    if raw_metrics is None:
        raw_metrics = {}
    if not isinstance(raw_metrics, dict):
        problems.append(f"line {n}: metrics should be an object like {{\"likes\": \"1.2K\"}}; ignored")
        raw_metrics = {}
    metrics = {}
    for m in METRICS:
        val = raw_metrics.get(m, obj.get(m))
        if m == "likes" and val is None:  # reddit "score" / "points" / "upvotes"
            for alt in ("score", "points", "upvotes"):
                if raw_metrics.get(alt, obj.get(alt)) is not None:
                    val = raw_metrics.get(alt, obj.get(alt))
                    break
        if m == "comments" and val is None:
            val = raw_metrics.get("replies", obj.get("replies"))
        if m == "shares" and val is None:
            val = raw_metrics.get("reposts", obj.get("reposts"))
        try:
            metrics[m] = common.parse_count(val)
        except ValueError:
            problems.append(f"line {n}: metrics.{m} = {val!r} is not a count (use 1200, \"1.2K\", "
                            f"\"3,900\" or \"2.1M\"); left empty")
            metrics[m] = None
    if all(v is None for v in metrics.values()):
        problems.append(f"line {n}: no metrics at all; it can't be scored")

    published_raw = obj.get("published")
    dt = common.parse_when(published_raw, now)
    if published_raw not in (None, "") and dt is None:
        problems.append(f"line {n}: published {published_raw!r} isn't a date I can read "
                        f"(use 2026-11-28, \"Nov 28\", \"3d\" or \"2 weeks ago\"); left empty")
    if dt is not None and dt > now + timedelta(days=1):
        problems.append(f"line {n}: published {published_raw!r} is in the future; left empty")
        dt = None

    fmt = str(obj.get("format") or "").strip().lower()
    if fmt and fmt not in FORMATS:
        problems.append(f"line {n}: format {fmt!r} isn't one of {', '.join(sorted(FORMATS))}; "
                        f"used {default_format(source, url)!r}")
        fmt = ""
    fmt = fmt or default_format(source, url)

    text = str(obj.get("text") or obj.get("caption") or "")
    title = str(obj.get("title") or "").strip() or common.first_line(text)
    item = common.make_item(
        url=url, author=show_author(source, author), title=title,
        published=common.iso(dt) if dt else None, fmt=fmt,
        views=metrics["views"], likes=metrics["likes"], comments=metrics["comments"],
        shares=metrics["shares"], text=text,
    )
    common.mark_comment_gate(item, text)  # on the full text, before trimming
    if published_raw not in (None, ""):
        item["published_raw"] = str(published_raw)
    if source == "reddit":
        item["source"] = "reddit"
    item["_kind"] = kind
    item["_author"] = author_key(source, author)
    item["_line"] = n
    return item


def main() -> int:
    common.force_utf8()
    ap = argparse.ArgumentParser(description="Turn browser research notes (JSONL) into research JSON.")
    ap.add_argument("--source", required=True, choices=SOURCES)
    ap.add_argument("--in", dest="inp", required=True, help="notes file, one JSON object per line")
    ap.add_argument("--out", help="where to write the JSON (it is printed either way)")
    ap.add_argument("--min-ratio", type=float, default=1.5,
                    help="drop scored items under this ratio (instagram, tiktok, youtube)")
    args = ap.parse_args()
    if args.min_ratio < 0:
        ap.error("--min-ratio must be 0 or more")
    try:
        lines = Path(args.inp).read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError as e:
        print(f"record.py: can't read --in {args.inp}: {e}", file=sys.stderr)
        return 2

    source = args.source
    now = common.now_utc()
    params = {"mode": "browser", "in": args.inp, "min_ratio": args.min_ratio}
    problems: list = []
    posts: list = []
    seen: dict = {}
    for n, raw in enumerate(lines, 1):
        raw = raw.strip()
        if not raw or raw.startswith("#") or raw.startswith("//"):
            continue
        try:
            item = parse_line(source, n, raw, now, problems)
        except Exception as e:  # never crash on one line
            problems.append(f"line {n}: could not read it ({type(e).__name__}: {e}); skipped")
            continue
        if item is None:
            continue
        if item["url"] and item["url"] in seen:
            first = seen[item["url"]]
            promoted = first["_kind"] == "baseline" and item["_kind"] == "item"
            if promoted:
                first["_kind"] = "item"  # recorded as baseline, then as an item: report it
            problems.append(f"line {n}: same url as line {first['_line']}; kept line {first['_line']}'s numbers"
                            + (" and reported it" if promoted else ""))
            continue
        if item["url"]:
            seen[item["url"]] = item
        posts.append(item)

    notes: list = []
    items: list = []
    reported = [p for p in posts if p["_kind"] == "item"]
    n_baseline = len(posts) - len(reported)
    below = small = unscored = 0

    if source in SCORE_METRICS:
        by_author: dict = {}
        for p in posts:
            by_author.setdefault(p["_author"], []).append(p)
        for p in reported:
            group = by_author[p["_author"]]
            if all(p["metrics"].get(m) is None for m in SCORE_METRICS[source]):
                unscored += 1
                p["baseline"], p["ratio"] = None, None
                p["note"] = "no metrics recorded, so it can't be scored"
                items.append(p)
                continue
            if len(group) < MIN_POSTS:
                small += 1
                p["baseline"], p["ratio"] = None, None
                p["note"] = (f"baseline too small: {len(group)} recorded post(s) by this author, "
                             f"need {MIN_POSTS} (add \"kind\": \"baseline\" lines for their other posts)")
                items.append(p)
                continue
            others = [q["metrics"] for q in group if q is not p]
            scored = common.best_ratio(p["metrics"], others, SCORE_METRICS[source])
            common.apply_ratio(p, scored)
            if scored is None:
                small += 1
                p["note"] = "baseline too small: the author's other posts lack the same metrics"
                items.append(p)
                continue
            if p["ratio"] < args.min_ratio:
                below += 1
                continue
            items.append(p)
    else:
        for p in reported:
            p["baseline"], p["ratio"] = None, None
            items.append(p)

    gated = sum(1 for p in items if p.get("comment_gate"))
    for p in posts:
        for k in ("_kind", "_author", "_line"):
            p.pop(k, None)

    def sort_key(i):
        m = i["metrics"]
        if source == "x":
            return (0, (m.get("likes") or 0) + (m.get("comments") or 0))
        if source == "reddit":
            return (0, m.get("likes") or 0)
        if i.get("ratio") is not None:
            return (1, i["ratio"])
        return (0, (m.get("likes") or 0) + (m.get("comments") or 0))

    items.sort(key=sort_key, reverse=True)

    notes.append(f"recorded by hand in the browser: {len(posts)} posts read from {args.inp} "
                 f"({len(reported)} to report, {n_baseline} baseline-only)")
    if source in SCORE_METRICS:
        by = {m: sum(1 for i in items if i.get("ratio_by") == m) for m in SCORE_METRICS[source]}
        on = ", ".join(f"{v} on {m}" for m, v in by.items() if v)
        notes.append(f"{len(items)} kept" + (f" ({on})" if on else "")
                     + (f"; {below} under {args.min_ratio:g}x dropped" if below else "")
                     + (f"; {small} with ratio null (baseline too small)" if small else "")
                     + (f"; {unscored} with ratio null (no metrics recorded)" if unscored else ""))
        notes.append(f"ratio = the largest of {', '.join(SCORE_METRICS[source])} vs the median of the "
                     f"author's other recorded posts (needs {MIN_POSTS}+ posts per author; a comments "
                     f"ratio needs {common.MIN_COMMENTS_FOR_RATIO}+ comments)")
    else:
        notes.append("no per-author baseline for " + source + "; ratio is null and items are sorted by "
                     + ("likes + comments" if source == "x" else "score (likes)"))
    if gated:
        notes.append(f"{gated} comment-gated post(s) (caption asks people to comment a word): \"comment_gate\": true")
    if problems:
        shown = problems[:MAX_LINE_NOTES]
        notes.extend(shown)
        if len(problems) > len(shown):
            notes.append(f"... and {len(problems) - len(shown)} more line problem(s)")
    notes.append("numbers are what the page showed (often rounded, e.g. 1.2K); dates from relative "
                 "times like \"3d\" are approximate")
    if source == "youtube":
        notes.append("browser mode: no same-format baseline and no paid-views flag (youtube.py does those)")
    common.emit(common.build_output(source, params, items, notes, sort_key=sort_key), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
