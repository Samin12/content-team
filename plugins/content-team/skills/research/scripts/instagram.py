"""Instagram outliers: posts (reels, carousels, single images) doing far better
than that account's own normal.

Uses ScrapeCreators (key: SCRAPECREATORS_API_KEY). Each call costs 1 credit.

  python instagram.py --handle lancehedrick --days 30 --out ig.json

For each handle: GET /v2/instagram/user/posts (the account's feed, about 12 posts
per call, all formats). A second call is made only when every post on the
first page is still inside --days. Baselines = median likes and median comments
of that account's fetched posts, not counting the post being scored. ratio = the
larger of likes / median likes and comments / median comments ("ratio_by" says
which; a comments ratio needs 10+ comments), so comment-gated posts ("comment
TEAM and I'll send you...") are not missed. Those get "comment_gate": true.
"""

from __future__ import annotations

import argparse
import sys

import common

BASE = "https://api.scrapecreators.com"
MAX_CALLS_PER_HANDLE = 2


def fmt_of(raw: dict) -> str:
    mt = raw.get("media_type")
    if mt == 8 or raw.get("carousel_media") or raw.get("carousel_media_count"):
        return "carousel"
    if mt == 2 or raw.get("product_type") == "clips" or raw.get("video_versions"):
        return "reel"
    return "image"


def caption_of(raw: dict) -> str:
    cap = raw.get("caption")
    if isinstance(cap, dict):
        return cap.get("text") or ""
    if isinstance(cap, str):
        return cap
    edges = (raw.get("edge_media_to_caption") or {}).get("edges") or []
    if edges:
        return (edges[0].get("node") or {}).get("text") or ""
    return ""


def published_of(raw: dict):
    ts = raw.get("taken_at") or raw.get("taken_at_timestamp")
    if isinstance(ts, (int, float)) or (isinstance(ts, str) and ts.isdigit()):
        return common.iso_from_ts(ts)
    dt = common.parse_iso(raw.get("created_at") or (ts if isinstance(ts, str) else None))
    return common.iso(dt) if dt else None


def parse_post(raw: dict, handle: str) -> dict:
    fmt = fmt_of(raw)
    code = raw.get("code") or raw.get("shortcode") or ""
    url = raw.get("url") or ""
    if not url and code:
        url = f"https://www.instagram.com/{'reel' if fmt == 'reel' else 'p'}/{code}/"
    user = raw.get("user") or raw.get("owner") or {}
    author = user.get("username") if isinstance(user, dict) else None
    text = caption_of(raw)
    published = published_of(raw)
    likes = common.to_int(raw.get("like_count"))
    if raw.get("like_and_view_counts_disabled"):
        likes = None
    item = common.make_item(
        url=url,
        author="@" + (author or handle),
        title=common.first_line(text),
        published=published,
        fmt=fmt,
        views=common.to_int(raw.get("play_count") or raw.get("ig_play_count")
                            or raw.get("video_view_count") or raw.get("view_count")),
        likes=likes,
        comments=common.to_int(raw.get("comment_count")),
        shares=common.to_int(raw.get("reshare_count") or raw.get("share_count")),
        text=text,
    )
    item["_dt"] = common.parse_iso(published)
    common.mark_comment_gate(item, text)  # on the full caption, before trimming
    return item


def fetch_handle(handle: str, key: str, since, notes: list, counter: dict) -> list:
    headers = {"x-api-key": key}
    raw_posts: list = []
    cursor = None
    for _ in range(MAX_CALLS_PER_HANDLE):
        params = {"handle": handle}
        if cursor:
            params["next_max_id"] = cursor
        counter["calls"] += 1
        data = common.get_json(f"{BASE}/v2/instagram/user/posts", params, headers, timeout=60)
        if isinstance(data, dict) and data.get("credits_remaining") is not None:
            counter["credits_remaining"] = data.get("credits_remaining")
        if isinstance(data, dict) and data.get("success") is False:
            raise common.HttpError(str(data.get("message") or data.get("error") or "request failed"))
        page = data.get("items") or data.get("posts") or data.get("data") or []
        raw_posts.extend(p for p in page if isinstance(p, dict))
        cursor = data.get("next_max_id") if data.get("more_available", True) else None
        dates = [common.parse_iso(published_of(p)) for p in page]
        dates = [d for d in dates if d]
        # Stop unless the whole page is still inside the window and there is more.
        if not page or not cursor or not dates or min(dates) < since:
            break
    return raw_posts


def main() -> int:
    common.force_utf8()
    ap = argparse.ArgumentParser(description="Instagram outlier posts (likes or comments vs the account's own medians).")
    ap.add_argument("--handle", action="append", default=[], help="Instagram handle or profile URL (repeatable)")
    ap.add_argument("--days", type=float, default=30)
    ap.add_argument("--min-ratio", type=float, default=1.5)
    ap.add_argument("--out")
    args = ap.parse_args()
    handles = [common.clean_handle(h) for h in args.handle]
    handles = [h for h in dict.fromkeys(handles) if h]
    if not handles:
        ap.error("give at least one --handle")
    if args.days <= 0:
        ap.error("--days must be positive")

    params = {"handle": handles, "days": args.days, "min_ratio": args.min_ratio}
    notes: list = []
    items: list = []
    key = common.get_key("SCRAPECREATORS_API_KEY")
    if not key:
        notes.append("skipped: SCRAPECREATORS_API_KEY not set (add it to ~/.content-team/.env)")
        common.emit(common.build_output("instagram", params, [], notes), args.out)
        return 0

    since = common.days_ago(args.days)
    counter = {"calls": 0, "credits_remaining": None}
    totals = {"likes": 0, "comments": 0, "gated": 0}
    for handle in handles:
        try:
            raw_posts = fetch_handle(handle, key, since, notes, counter)
        except common.HttpError as e:
            notes.append(f"@{handle}: {e}")
            if e.status in (401, 402, 403):
                notes.append("stopping: ScrapeCreators key rejected or out of credits")
                break
            continue
        posts = []
        seen = set()
        for raw in raw_posts:
            try:
                p = parse_post(raw, handle)
            except Exception as e:  # one bad post never stops the run
                notes.append(f"@{handle}: skipped a post ({type(e).__name__})")
                continue
            if p["url"] and p["url"] not in seen:
                seen.add(p["url"])
                posts.append(p)
        if not posts:
            notes.append(f"@{handle}: no posts returned (private, renamed, or empty)")
            continue
        scored, no_base = common.score_against_own(posts, since, ("likes", "comments"))
        kept = [v for v in scored if v["ratio"] is not None and v["ratio"] >= args.min_ratio]
        by_likes = sum(1 for v in kept if v.get("ratio_by") == "likes")
        by_comments = sum(1 for v in kept if v.get("ratio_by") == "comments")
        gated = sum(1 for v in kept if v.get("comment_gate"))
        totals["likes"] += by_likes
        totals["comments"] += by_comments
        totals["gated"] += gated
        notes.append(f"@{handle}: {len(posts)} posts fetched, {len(scored)} in the last "
                     f"{args.days:g} days, {len(kept)} at >= {args.min_ratio:g}x "
                     f"({by_likes} on likes, {by_comments} on comments), "
                     f"{len(scored) - len(kept) - no_base} below dropped"
                     + (f", {no_base} without a usable baseline (likes hidden or too few posts)" if no_base else "")
                     + (f"; {gated} comment-gated (caption asks people to comment a word)" if gated else ""))
        items.extend(kept)

    notes.append(f"ratio = the larger of likes/median likes and comments/median comments "
                 f"(comments count only from {common.MIN_COMMENTS_FOR_RATIO}+ comments); "
                 f"{totals['likes']} kept on likes, {totals['comments']} on comments"
                 + (f"; {totals['gated']} comment-gated post(s) (\"comment_gate\": true)" if totals["gated"] else ""))
    notes.append(f"ScrapeCreators calls used: {counter['calls']} (1 credit each)"
                 + (f"; {counter['credits_remaining']} credits left" if counter["credits_remaining"] is not None else ""))
    notes.append("baseline is small (the account's latest ~12-24 posts); treat ratios as a rough signal")
    common.emit(common.build_output("instagram", params, items, notes), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
