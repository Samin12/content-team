"""TikTok outliers: videos doing far better than that account's own normal.

Uses ScrapeCreators (key: SCRAPECREATORS_API_KEY). Each call costs 1 credit.

  python tiktok.py --handle lancehedrick --days 30 --out tt.json

For each handle: GET /v3/tiktok/profile/videos?sort_by=latest (one page of the
newest videos). A second call is made only when every video on the first page
is still inside --days. Baselines = median likes and median comments of that
account's fetched videos, not counting the one being scored. ratio = the larger
of the two ratios ("ratio_by" says which; a comments ratio needs 10+ comments).
Comment-gated captions get "comment_gate": true.
"""

from __future__ import annotations

import argparse
import sys

import common

URL = "https://api.scrapecreators.com/v3/tiktok/profile/videos"
MAX_CALLS_PER_HANDLE = 2


def parse_video(raw: dict, handle: str) -> dict:
    stats = raw.get("statistics") if isinstance(raw.get("statistics"), dict) else {}
    author = raw.get("author") if isinstance(raw.get("author"), dict) else {}
    name = author.get("unique_id") or handle
    vid = str(raw.get("aweme_id") or raw.get("id") or "")
    url = (raw.get("share_url") or "").split("?")[0]
    if not url and vid:
        url = f"https://www.tiktok.com/@{name}/video/{vid}"
    published = common.iso_from_ts(raw.get("create_time"))
    text = raw.get("desc") or ""
    item = common.make_item(
        url=url,
        author="@" + name,
        title=common.first_line(text),
        published=published,
        fmt="short",
        views=common.to_int(stats.get("play_count")),
        likes=common.to_int(stats.get("digg_count")),
        comments=common.to_int(stats.get("comment_count")),
        shares=common.to_int(stats.get("share_count")),
        text=text,
    )
    item["_dt"] = common.parse_iso(published)
    common.mark_comment_gate(item, text)  # on the full caption, before trimming
    item["_pinned"] = bool(raw.get("is_top"))
    return item


def fetch_handle(handle: str, key: str, since, counter: dict) -> list:
    headers = {"x-api-key": key}
    raw_videos: list = []
    cursor = None
    for _ in range(MAX_CALLS_PER_HANDLE):
        params = {"handle": handle, "sort_by": "latest"}
        if cursor:
            params["max_cursor"] = cursor
        counter["calls"] += 1
        data = common.get_json(URL, params, headers, timeout=60)
        if isinstance(data, dict) and data.get("credits_remaining") is not None:
            counter["credits_remaining"] = data.get("credits_remaining")
        if isinstance(data, dict) and data.get("success") is False:
            raise common.HttpError(str(data.get("message") or data.get("error") or "request failed"))
        page = [v for v in (data.get("aweme_list") or data.get("data") or []) if isinstance(v, dict)]
        raw_videos.extend(page)
        cursor = data.get("max_cursor") if data.get("has_more") else None
        dates = [common.parse_iso(common.iso_from_ts(v.get("create_time"))) for v in page
                 if not v.get("is_top")]
        dates = [d for d in dates if d]
        if not page or not cursor or not dates or min(dates) < since:
            break
    return raw_videos


def main() -> int:
    common.force_utf8()
    ap = argparse.ArgumentParser(description="TikTok outlier videos (likes or comments vs the account's own medians).")
    ap.add_argument("--handle", action="append", default=[], help="TikTok handle or profile URL (repeatable)")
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
        common.emit(common.build_output("tiktok", params, [], notes), args.out)
        return 0

    since = common.days_ago(args.days)
    counter = {"calls": 0, "credits_remaining": None}
    totals = {"likes": 0, "comments": 0, "gated": 0}
    for handle in handles:
        try:
            raw_videos = fetch_handle(handle, key, since, counter)
        except common.HttpError as e:
            notes.append(f"@{handle}: {e}")
            if e.status in (401, 402, 403):
                notes.append("stopping: ScrapeCreators key rejected or out of credits")
                break
            continue
        videos, seen = [], set()
        for raw in raw_videos:
            try:
                v = parse_video(raw, handle)
            except Exception as e:  # one bad video never stops the run
                notes.append(f"@{handle}: skipped a video ({type(e).__name__})")
                continue
            v.pop("_pinned", None)
            if v["url"] and v["url"] not in seen:
                seen.add(v["url"])
                videos.append(v)
        if not videos:
            notes.append(f"@{handle}: no videos returned (private, renamed, or empty)")
            continue
        scored, no_base = common.score_against_own(videos, since, ("likes", "comments"))
        kept = [v for v in scored if v["ratio"] is not None and v["ratio"] >= args.min_ratio]
        by_likes = sum(1 for v in kept if v.get("ratio_by") == "likes")
        by_comments = sum(1 for v in kept if v.get("ratio_by") == "comments")
        gated = sum(1 for v in kept if v.get("comment_gate"))
        totals["likes"] += by_likes
        totals["comments"] += by_comments
        totals["gated"] += gated
        notes.append(f"@{handle}: {len(videos)} videos fetched, {len(scored)} in the last "
                     f"{args.days:g} days, {len(kept)} at >= {args.min_ratio:g}x "
                     f"({by_likes} on likes, {by_comments} on comments), "
                     f"{len(scored) - len(kept) - no_base} below dropped"
                     + (f", {no_base} without a usable baseline" if no_base else "")
                     + (f"; {gated} comment-gated (caption asks people to comment a word)" if gated else ""))
        items.extend(kept)

    notes.append(f"ratio = the larger of likes/median likes and comments/median comments "
                 f"(comments count only from {common.MIN_COMMENTS_FOR_RATIO}+ comments); "
                 f"{totals['likes']} kept on likes, {totals['comments']} on comments"
                 + (f"; {totals['gated']} comment-gated post(s) (\"comment_gate\": true)" if totals["gated"] else ""))
    notes.append(f"ScrapeCreators calls used: {counter['calls']} (1 credit each)"
                 + (f"; {counter['credits_remaining']} credits left" if counter["credits_remaining"] is not None else ""))
    common.emit(common.build_output("tiktok", params, items, notes), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
