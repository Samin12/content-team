"""What people discuss: top Reddit posts and Hacker News stories. No keys, free.

  python community.py --subreddit espresso --query "grinder" --days 30 --max 20 --out community.json

Reddit: each subreddit's top posts for the period (top.json); with --query, also a
search inside those subreddits (or all of Reddit when no --subreddit is given).
If Reddit blocks the request (403/429), it falls back to old.reddit.com and then
to the RSS feed (RSS has no scores). Notes say which path worked.
Hacker News (only with --query / --hn-query): Algolia search of story titles in the window.
metrics: likes = score/points, comments = comment count. ratio is null.
--max applies to each of Reddit and HN separately.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET

import common

REDDIT_HOSTS = ["https://www.reddit.com", "https://old.reddit.com"]
REDDIT_UA = "content-team-research/0.1 (Reddit research script for creators)"
HN_URL = "https://hn.algolia.com/api/v1/search"


def reddit_t(days: float) -> str:
    if days <= 1:
        return "day"
    if days <= 7:
        return "week"
    if days <= 31:
        return "month"
    if days <= 365:
        return "year"
    return "all"


class Reddit:
    def __init__(self):
        self.paths_used: dict = {}  # "www json" / "old json" / "rss" -> count
        self.blocked_json = False
        self.failures_in_a_row = 0

    def listing(self, path: str, params: dict) -> list:
        """Return raw post dicts (the `data` of each child). Tries JSON on www,
        then old.reddit, then RSS. RSS items carry only title/url/author/date.
        Any failure (403, 429, a redirect to a login page) moves to the next path."""
        headers = {"User-Agent": REDDIT_UA}
        errors = []
        if not self.blocked_json:
            for host in REDDIT_HOSTS:
                try:
                    data = common.get_json(f"{host}{path}.json", {**params, "raw_json": 1}, headers, timeout=30)
                    children = ((data or {}).get("data") or {}).get("children")
                    if children is None:
                        raise common.HttpError("unexpected JSON shape", 200)
                    label = ("www" if "www." in host else "old") + " json"
                    self.paths_used[label] = self.paths_used.get(label, 0) + 1
                    self.failures_in_a_row = 0
                    return [c.get("data") for c in children if isinstance(c, dict) and c.get("data")]
                except common.HttpError as e:
                    if e.status == 404:
                        raise common.HttpError("not found (check the subreddit name)", 404)
                    errors.append(f"{host.split('//')[1]} json {e.status or 'error'}"
                                  + (" (login page)" if e.status == 200 else ""))
            self.blocked_json = True  # don't keep hammering JSON this run
        # RSS fallback (path/.rss form; one polite retry on 429)
        rss_path = path.rstrip("/") + "/.rss"
        for attempt in range(2):
            try:
                text = common.get_text(f"https://www.reddit.com{rss_path}", params,
                                       {"User-Agent": REDDIT_UA, "Accept": "application/atom+xml"},
                                       timeout=30)
                self.paths_used["rss"] = self.paths_used.get("rss", 0) + 1
                self.failures_in_a_row = 0
                return parse_rss(text)
            except common.HttpError as e:
                if e.status == 429 and attempt == 0:
                    time.sleep(4)
                    continue
                errors.append(f"rss {e.status or 'error'}")
                break
        self.failures_in_a_row += 1
        raise common.HttpError("all Reddit paths failed (" + "; ".join(errors) + ")")


def parse_rss(text: str) -> list:
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return out
    for entry in root.findall("a:entry", ns):
        link = entry.find("a:link", ns)
        href = link.get("href") if link is not None else ""
        author = entry.findtext("a:author/a:name", default="", namespaces=ns)
        updated = entry.findtext("a:published", default="", namespaces=ns) or \
            entry.findtext("a:updated", default="", namespaces=ns)
        dt = common.parse_iso(updated)
        content = entry.findtext("a:content", default="", namespaces=ns)
        m = re.search(r"/comments/([a-z0-9]+)/", href or "")
        out.append({
            "id": m.group(1) if m else href,
            "title": entry.findtext("a:title", default="", namespaces=ns),
            "permalink": urllib.parse.urlsplit(href).path if href else "",
            "author": re.sub(r"^/?u/", "", author),
            "created_utc": dt.timestamp() if dt else None,
            "selftext": re.sub(r"<[^>]+>", " ", content or ""),
            "score": None, "num_comments": None, "is_self": True,
            "subreddit": (re.search(r"/r/([^/]+)/", href or "") or [None, ""])[1],
        })
    return out


def reddit_item(p: dict) -> dict:
    permalink = p.get("permalink") or ""
    url = "https://www.reddit.com" + permalink if permalink.startswith("/") else (p.get("url") or "")
    body = p.get("selftext") or ""
    if not p.get("is_self") and p.get("url"):
        body = (p.get("url") + "\n" + body).strip()
    item = common.make_item(
        url=url,
        author="u/" + (p.get("author") or "?"),
        title=p.get("title") or "",
        published=common.iso_from_ts(p.get("created_utc")),
        fmt="post" if p.get("is_self", True) else "link",
        views=None,
        likes=common.to_int(p.get("score")),
        comments=common.to_int(p.get("num_comments")),
        shares=None,
        baseline=None, ratio_value=None,
        text=body,
        source="reddit",
    )
    if p.get("subreddit"):
        item["subreddit"] = p["subreddit"]
    return item


def run_reddit(subs: list, queries: list, days: float, max_n: int, notes: list) -> list:
    reddit = Reddit()
    t = reddit_t(days)
    since = common.days_ago(days).timestamp()
    posts: dict = {}
    jobs = []
    for sub in subs:
        jobs.append((f"/r/{sub}/top", {"t": t, "limit": 50}, f"r/{sub} top"))
        for q in queries:
            jobs.append((f"/r/{sub}/search", {"q": q, "restrict_sr": 1, "sort": "top", "t": t, "limit": 50},
                         f"r/{sub} search '{q}'"))
    if not subs:
        for q in queries:
            jobs.append(("/search", {"q": q, "sort": "top", "t": t, "limit": 50}, f"Reddit search '{q}'"))
    for n, (path, params, label) in enumerate(jobs):
        if reddit.failures_in_a_row >= 2:
            notes.append(f"Reddit: stopped after repeated blocks; {len(jobs) - n} request(s) not tried. "
                         "Reddit blocks some networks without a login; try again later or from another network")
            break
        try:
            found = reddit.listing(path, params)
        except common.HttpError as e:
            notes.append(f"{label}: {e}")
            continue
        except Exception as e:  # never crash on one bad listing
            notes.append(f"{label}: {type(e).__name__}: {e}")
            continue
        kept = 0
        for p in found:
            if not isinstance(p, dict) or p.get("stickied"):
                continue
            created = p.get("created_utc")
            if created is not None and float(created) < since:
                continue
            pid = p.get("id") or p.get("permalink")
            if pid and pid not in posts:
                try:
                    posts[pid] = reddit_item(p)
                    kept += 1
                except Exception as e:
                    notes.append(f"{label}: skipped a post ({type(e).__name__})")
        if not found:
            notes.append(f"{label}: nothing returned (check the subreddit name)")
    if reddit.paths_used:
        notes.append("Reddit path used: " + ", ".join(f"{k} x{v}" for k, v in reddit.paths_used.items()))
    if "rss" in reddit.paths_used:
        notes.append("Reddit JSON was blocked; RSS posts have no score or comment counts")
    items = sorted(posts.values(), key=lambda i: i["metrics"]["likes"] or 0, reverse=True)
    if len(items) > max_n:
        notes.append(f"Reddit: {len(items)} posts found, top {max_n} kept")
    return items[:max_n]


def run_hn(queries: list, days: float, max_n: int, notes: list) -> list:
    since = int(common.days_ago(days).timestamp())
    stories: dict = {}
    for q in queries:
        try:
            data = common.get_json(HN_URL, {
                "query": q, "tags": "story", "numericFilters": f"created_at_i>{since}",
                "restrictSearchableAttributes": "title", "typoTolerance": "false",
                "hitsPerPage": 50,
            }, timeout=30)
        except common.HttpError as e:
            notes.append(f"HN '{q}': {e}")
            continue
        hits = data.get("hits") or []
        for h in hits:
            oid = h.get("objectID")
            if not oid or oid in stories:
                continue
            try:
                ext = h.get("url") or ""
                stories[oid] = common.make_item(
                    url=f"https://news.ycombinator.com/item?id={oid}",
                    author=h.get("author") or "",
                    title=h.get("title") or h.get("story_title") or "",
                    published=common.iso_from_ts(h.get("created_at_i")) or h.get("created_at"),
                    fmt="link" if ext else "post",
                    views=None,
                    likes=common.to_int(h.get("points")),
                    comments=common.to_int(h.get("num_comments")),
                    shares=None,
                    baseline=None, ratio_value=None,
                    text=(ext + "\n" + (h.get("story_text") or "")).strip(),
                    source="hn",
                )
            except Exception as e:
                notes.append(f"HN '{q}': skipped a story ({type(e).__name__})")
        if not hits:
            notes.append(f"HN '{q}': no stories in the window")
    items = sorted(stories.values(), key=lambda i: i["metrics"]["likes"] or 0, reverse=True)
    if len(items) > max_n:
        notes.append(f"HN: {len(items)} stories found, top {max_n} kept")
    return items[:max_n]


def main() -> int:
    common.force_utf8()
    ap = argparse.ArgumentParser(description="Top Reddit posts and Hacker News stories (no key needed).")
    ap.add_argument("--subreddit", action="append", default=[], help="subreddit name, with or without r/ (repeatable)")
    ap.add_argument("--query", action="append", default=[], help="search phrase for Reddit and HN (repeatable)")
    ap.add_argument("--hn-query", action="append", default=[], help="search phrase for HN only (repeatable)")
    ap.add_argument("--days", type=float, default=30)
    ap.add_argument("--max", type=int, default=20, help="max items per source (Reddit, HN)")
    ap.add_argument("--out")
    args = ap.parse_args()
    subs = [re.sub(r"^(?:https?://[^/]+)?/?r/", "", s.strip()).strip("/") for s in args.subreddit]
    subs = [s for s in dict.fromkeys(subs) if s]
    queries = [q.strip() for q in args.query if q.strip()]
    hn_queries = list(dict.fromkeys(queries + [q.strip() for q in args.hn_query if q.strip()]))
    if not subs and not hn_queries:
        ap.error("give at least one --subreddit or --query")
    if args.days <= 0 or args.max <= 0:
        ap.error("--days and --max must be positive")

    params = {"subreddit": subs, "query": queries, "hn_query": args.hn_query,
              "days": args.days, "max": args.max}
    notes: list = []
    items: list = []
    if subs or queries:
        items += run_reddit(subs, queries, args.days, args.max, notes)
    if hn_queries:
        items += run_hn(hn_queries, args.days, args.max, notes)
    else:
        notes.append("HN skipped: no --query given")

    def sort_key(i):
        return i["metrics"]["likes"] or 0

    common.emit(common.build_output("community", params, items, notes, sort_key=sort_key), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
