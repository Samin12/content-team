"""YouTube outliers: videos doing far better than their own channel's normal.

Uses the YouTube Data API v3 (key: YOUTUBE_API_KEY, free 10,000 units/day).

  python youtube.py --query "espresso at home" --channel @lancehedrick --days 14 --out yt.json

Query mode  (--query): search.list, newest videos ordered by views (100 units per query).
Channel mode (--channel): the channel's uploads playlist, videos from the last --days (about 2 units).
Every candidate is scored against its channel's baseline: the median views of the
channel's recent uploads of the SAME format (short <= 180 s vs long), up to 30 of them
found in the last 50 uploads, not counting the candidate. ratio = views / median.
With fewer than 5 same-format uploads it falls back to a mixed median, marks
baseline.format "mixed" and adds a "note" to that item.

Junk filters (on by default, each can be changed or turned off):
  --min-median 300        drop items whose channel baseline median is below this many views
                          (a 3-view median makes any video an "outlier"); 0 turns it off
  paid-views flag         like rate (likes/views) under --paid-like-rate (0.4%) with views >=
                          --paid-min-views (20,000), or views >= --paid-subs-x (20) x the channel's
                          subscribers with a like rate under --paid-subs-like-rate (0.5%): the item is
                          kept but gets "flag": "possible paid views" (+ "flag_reason") and sorts to
                          the bottom; --no-paid-flag turns it off
  --exclude-channel X     (repeatable) drop a channel: @handle, channel URL, UC id or exact name
  --language en           search results only: asks search.list for this language
                          (relevanceLanguage), then drops videos whose audio language tag
                          (defaultAudioLanguage, else defaultLanguage) is set to another language,
                          and, for "en" only, videos whose title + channel name are mostly in a
                          non-Latin script. "any" turns it off. Watched --channel videos are kept.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
import urllib.parse

import common

API = "https://www.googleapis.com/youtube/v3"
SHORT_MAX_S = 180
BASELINE_N = 30        # at most this many same-format uploads in a baseline
SCAN_N = 50            # look through this many recent uploads to find them (one API call)
SAME_FORMAT_MIN = 5    # fewer same-format uploads than this -> mixed baseline + item note
PAID_FLAG = "possible paid views"
LANG_RE = re.compile(r"^[a-z]{2,3}(?:-[a-z0-9]{2,8})*$", re.I)
NO_LANG_TAGS = {"zxx", "und", "mul", "mis", ""}   # "no speech", "undetermined", ...
NON_LATIN_SHARE = 0.4  # title + channel letters in a non-Latin script above this share -> not English
DUR_RE = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


class QuotaExceeded(Exception):
    pass


class YouTube:
    def __init__(self, key: str):
        self.key = key
        self.units = 0

    def call(self, endpoint: str, params: dict, units: int) -> dict:
        self.units += units
        try:
            return common.get_json(f"{API}/{endpoint}", {**params, "key": self.key})
        except common.HttpError as e:
            reason = ""
            body = e.body if isinstance(e.body, dict) else {}
            try:
                reason = body["error"]["errors"][0]["reason"]
            except (KeyError, IndexError, TypeError):
                pass
            if reason in ("quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded"):
                raise QuotaExceeded(reason)
            raise

    def videos(self, ids: list) -> dict:
        """videos.list in batches of 50 (1 unit per batch)."""
        out: dict = {}
        ids = list(dict.fromkeys(i for i in ids if i))
        for i in range(0, len(ids), 50):
            body = self.call("videos", {
                "part": "snippet,statistics,contentDetails",
                "id": ",".join(ids[i:i + 50]), "maxResults": 50,
            }, 1)
            for raw in body.get("items", []):
                v = parse_video(raw)
                out[v["id"]] = v
        return out

    def channels(self, ids: list) -> dict:
        out: dict = {}
        ids = list(dict.fromkeys(i for i in ids if i))
        for i in range(0, len(ids), 50):
            body = self.call("channels", {
                "part": "snippet,statistics,contentDetails", "id": ",".join(ids[i:i + 50]),
            }, 1)
            for raw in body.get("items", []):
                out[raw["id"]] = parse_channel(raw)
        return out

    def resolve_channel(self, value: str) -> dict | None:
        """@handle, channel URL (/@h, /channel/UC.., /user/x, /c/x) or UC id."""
        v = value.strip()
        params = None
        if "youtube.com" in v or "youtu.be" in v:
            path = [p for p in urllib.parse.urlsplit(v if "://" in v else "https://" + v).path.split("/") if p]
            if path and path[0].startswith("@"):
                params = {"forHandle": path[0]}
            elif len(path) >= 2 and path[0] == "channel":
                params = {"id": path[1]}
            elif len(path) >= 2 and path[0] == "user":
                params = {"forUsername": path[1]}
            elif len(path) >= 2 and path[0] == "c":
                params = {"forHandle": "@" + path[1]}  # legacy custom URLs usually match the handle
        elif re.fullmatch(r"UC[\w-]{22}", v):
            params = {"id": v}
        else:
            params = {"forHandle": v if v.startswith("@") else "@" + v}
        if not params:
            return None
        body = self.call("channels", {"part": "snippet,statistics,contentDetails", **params}, 1)
        items = body.get("items") or []
        return parse_channel(items[0]) if items else None

    def uploads(self, playlist_id: str) -> list:
        """Newest up to 50 upload ids (1 unit)."""
        body = self.call("playlistItems", {
            "part": "contentDetails", "playlistId": playlist_id, "maxResults": 50,
        }, 1)
        return [i["contentDetails"]["videoId"] for i in body.get("items", [])
                if i.get("contentDetails", {}).get("videoId")]


def parse_duration(value) -> int:
    m = DUR_RE.match(value or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def parse_video(raw: dict) -> dict:
    sn = raw.get("snippet", {})
    st = raw.get("statistics", {})
    return {
        "id": raw.get("id", ""),
        "title": sn.get("title", ""),
        "description": sn.get("description", ""),
        "channelId": sn.get("channelId", ""),
        "channelTitle": sn.get("channelTitle", ""),
        "publishedAt": sn.get("publishedAt", ""),
        "live": sn.get("liveBroadcastContent") in ("live", "upcoming"),
        "durationS": parse_duration(raw.get("contentDetails", {}).get("duration")),
        "views": common.to_int(st.get("viewCount")),
        "likes": common.to_int(st.get("likeCount")),
        "comments": common.to_int(st.get("commentCount")),
        "audioLang": sn.get("defaultAudioLanguage") or "",
        "metaLang": sn.get("defaultLanguage") or "",
    }


def fmt_of(v: dict) -> str:
    return "short" if 0 < v["durationS"] <= SHORT_MAX_S else "long"


def norm_name(value: str) -> str:
    return " ".join(str(value or "").lower().split())


def exclude_keys(values: list) -> set:
    """--exclude-channel values -> a set of lowercase keys to match: UC ids, @handles, names."""
    keys = set()
    for raw in values:
        v = str(raw or "").strip()
        if not v:
            continue
        if "youtube.com" in v or "youtu.be" in v:
            path = [p for p in urllib.parse.urlsplit(v if "://" in v else "https://" + v).path.split("/") if p]
            if path and path[0].startswith("@"):
                v = path[0]
            elif len(path) >= 2 and path[0] in ("channel", "user", "c"):
                v = path[1] if path[0] == "channel" else "@" + path[1]
        keys.add(norm_name(v))
        if v.startswith("@"):
            keys.add(norm_name(v[1:]))  # "@SharkNinja" also matches a channel named "SharkNinja"
    return keys


def is_excluded(ch: dict, keys: set) -> bool:
    if not keys or not ch:
        return False
    handle = norm_name(ch.get("handle"))
    cands = {norm_name(ch.get("id")), norm_name(ch.get("title")), handle}
    if handle:
        cands.add(handle if handle.startswith("@") else "@" + handle)
    return bool(cands & keys - {""})


def paid_reason(v: dict, subs, a) -> str | None:
    """Why an item looks like paid/promoted views, or None."""
    views, likes = v.get("views"), v.get("likes")
    if not views or likes is None:
        return None  # likes hidden: can't tell
    rate = likes / views
    if views >= a.paid_min_views and rate < a.paid_like_rate:
        return (f"{likes:,} likes on {views:,} views ({rate:.2%} like rate, "
                f"under {a.paid_like_rate:.1%} at {a.paid_min_views:,}+ views)")
    if subs and views >= a.paid_subs_x * subs and rate < a.paid_subs_like_rate:
        return (f"{views:,} views is {views / subs:.0f}x the channel's {subs:,} subscribers "
                f"with a {rate:.2%} like rate (under {a.paid_subs_like_rate:.0%})")
    return None


def lang_primary(tag: str) -> str:
    return str(tag or "").strip().lower().split("-")[0].split("_")[0]


def non_latin_share(text: str) -> float:
    """Share of letters outside the Latin script. CJK, kana and Hangul letters count
    double (one of them carries about a word), so "Claude Code 完全指南" reads as Chinese."""
    latin = other = 0.0
    for ch in text or "":
        if not ch.isalpha():
            continue
        name = unicodedata.name(ch, "")
        if name.startswith("LATIN"):
            latin += 1
        elif name.startswith(("CJK", "HIRAGANA", "KATAKANA", "HANGUL")):
            other += 2
        else:
            other += 1
    total = latin + other
    return other / total if total else 0.0


def lang_tag(v: dict) -> str:
    """The video's language tag: defaultAudioLanguage, else defaultLanguage ("" if neither)."""
    for tag in (v.get("audioLang"), v.get("metaLang")):
        if lang_primary(tag) not in NO_LANG_TAGS:
            return lang_primary(tag)
    return ""


def language_drop(v: dict, lang: str) -> str | None:
    """Why a search result is not in `lang` ("tag" or "script"), or None to keep it."""
    want, tag = lang_primary(lang), lang_tag(v)
    if tag and tag != want:
        return "tag"
    if want == "en" and non_latin_share(f"{v.get('title', '')} {v.get('channelTitle', '')}") > NON_LATIN_SHARE:
        return "script"
    return None


def parse_channel(raw: dict) -> dict:
    st = raw.get("statistics", {})
    subs = None
    if not st.get("hiddenSubscriberCount"):
        subs = common.to_int(st.get("subscriberCount"))
    return {
        "id": raw.get("id"),
        "title": raw.get("snippet", {}).get("title", ""),
        "handle": raw.get("snippet", {}).get("customUrl", ""),
        "subs": subs,
        "uploads": raw.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads"),
    }


def main() -> int:
    common.force_utf8()
    ap = argparse.ArgumentParser(description="YouTube outlier videos (views vs the channel's own median).")
    ap.add_argument("--query", action="append", default=[], help="search phrase (repeatable)")
    ap.add_argument("--channel", action="append", default=[], help="@handle, channel URL or UC id (repeatable)")
    ap.add_argument("--days", type=float, default=14)
    ap.add_argument("--subs-min", type=int, default=0, help="query mode: skip channels below this")
    ap.add_argument("--subs-max", type=int, default=None, help="query mode: skip channels above this")
    ap.add_argument("--min-ratio", type=float, default=1.5)
    ap.add_argument("--max", type=int, default=25)
    ap.add_argument("--min-median", type=float, default=300,
                    help="drop items whose channel's baseline median views is below this (0 = off)")
    ap.add_argument("--exclude-channel", action="append", default=[],
                    help="@handle, channel URL, UC id or exact channel name to drop (repeatable)")
    ap.add_argument("--language", default="en",
                    help='search results in this language only (ISO code, default "en"; "any" = off)')
    ap.add_argument("--no-paid-flag", action="store_true", help="don't flag possible paid views")
    ap.add_argument("--paid-like-rate", type=float, default=0.004,
                    help="flag when likes/views is under this (default 0.004 = 0.4%%) ...")
    ap.add_argument("--paid-min-views", type=int, default=20000, help="... and views are at least this")
    ap.add_argument("--paid-subs-x", type=float, default=20,
                    help="also flag when views >= this many x the channel's subscribers ...")
    ap.add_argument("--paid-subs-like-rate", type=float, default=0.005,
                    help="... and likes/views is under this (default 0.005 = 0.5%%)")
    ap.add_argument("--out")
    args = ap.parse_args()
    if not args.query and not args.channel:
        ap.error("give at least one --query or --channel")
    if args.days <= 0 or args.max <= 0:
        ap.error("--days and --max must be positive")
    if args.min_median < 0:
        ap.error("--min-median must be 0 or more")
    lang = (args.language or "").strip()
    if lang.lower() in ("any", "all", "off", "none", ""):
        lang = None
    elif not LANG_RE.match(lang):
        ap.error('--language must be a language code like "en", "es" or "pt-BR", or "any"')
    excl = exclude_keys(args.exclude_channel)

    params = {"query": args.query, "channel": args.channel, "days": args.days,
              "subs_min": args.subs_min, "subs_max": args.subs_max,
              "min_ratio": args.min_ratio, "max": args.max, "min_median": args.min_median,
              "exclude_channel": args.exclude_channel, "language": lang or "any",
              "paid_flag": None if args.no_paid_flag else {
                  "like_rate": args.paid_like_rate, "min_views": args.paid_min_views,
                  "subs_x": args.paid_subs_x, "subs_like_rate": args.paid_subs_like_rate}}
    notes: list = []
    items: list = []

    key = common.get_key("YOUTUBE_API_KEY")
    if not key:
        notes.append("skipped: YOUTUBE_API_KEY not set (add it to ~/.content-team/.env)")
        common.emit(common.build_output("youtube", params, [], notes), args.out)
        return 0

    yt = YouTube(key)
    since = common.days_ago(args.days)
    published_after = common.iso(since)
    candidates: dict = {}        # video id -> how we found it
    channel_info: dict = {}      # channel id -> parsed channel
    upload_ids: dict = {}        # channel id -> newest upload ids (baseline cache)
    stats: dict = {}             # video id -> parsed video (stats cache)
    subs_dropped = 0
    no_baseline = 0
    below = 0
    low_median = 0
    excluded: dict = {}          # channel title -> videos dropped
    lang_dropped = {"tag": 0, "script": 0}
    lang_examples: list = []     # a few dropped titles, so the filter can be checked by eye
    stopped = None

    try:
        # ---- channel mode
        for value in args.channel:
            try:
                ch = yt.resolve_channel(value)
            except common.HttpError as e:
                notes.append(f"channel {value}: {e}")
                continue
            if not ch or not ch.get("uploads"):
                notes.append(f"channel {value}: not found")
                continue
            if is_excluded(ch, excl):
                notes.append(f"channel {value}: on the exclude list, skipped")
                continue
            channel_info[ch["id"]] = ch
            ids = yt.uploads(ch["uploads"])
            upload_ids[ch["id"]] = ids
            stats.update(yt.videos(ids[:SCAN_N]))
            recent = [i for i in ids if i in stats
                      and (common.parse_iso(stats[i]["publishedAt"]) or since) >= since]
            for vid in recent:
                candidates.setdefault(vid, f"channel {value}")
            if not recent:
                notes.append(f"channel {value}: no uploads in the last {args.days:g} days")

        # ---- query mode
        search_ids: dict = {}
        for q in args.query:
            try:
                body = yt.call("search", {
                    "part": "id", "q": q, "type": "video", "order": "viewCount",
                    "publishedAfter": published_after, "maxResults": 50,
                    "relevanceLanguage": lang,  # None is left out of the request
                }, 100)
            except common.HttpError as e:
                notes.append(f"search '{q}': {e}")
                continue
            found = [i.get("id", {}).get("videoId") for i in body.get("items", [])]
            for vid in found:
                if vid and vid not in candidates:
                    search_ids.setdefault(vid, f'search "{q}"')
        if search_ids:
            stats.update(yt.videos([v for v in search_ids if v not in stats]))
            if lang:  # before the channel lookups, so dropped videos cost nothing more
                for vid in list(search_ids):
                    why = language_drop(stats[vid], lang) if vid in stats else None
                    if why:
                        lang_dropped[why] += 1
                        v = stats[vid]
                        tag = lang_tag(v) if why == "tag" else "non-Latin title"
                        lang_examples.append(f'"{common.first_line(v["title"], 50)}" ({tag})')
                        del search_ids[vid]
            need = {stats[v]["channelId"] for v in search_ids if v in stats} - set(channel_info)
            channel_info.update(yt.channels(list(need)))
            for vid, how in search_ids.items():
                v = stats.get(vid)
                if not v:
                    continue
                ch = channel_info.get(v["channelId"]) or {}
                if is_excluded(ch, excl) or (excl and norm_name(v["channelTitle"]) in excl):
                    name = ch.get("title") or v["channelTitle"]
                    excluded[name] = excluded.get(name, 0) + 1
                    continue
                subs = ch.get("subs")
                if subs is not None and (subs < args.subs_min or
                                         (args.subs_max is not None and subs > args.subs_max)):
                    subs_dropped += 1
                    continue
                if subs is None and (args.subs_min > 0 or args.subs_max is not None):
                    subs_dropped += 1  # hidden subscriber count; can't check the range
                    continue
                candidates[vid] = how

        # ---- score
        for vid, how in candidates.items():
            v = stats.get(vid)
            if not v or v["views"] is None or v["live"]:
                continue
            ch_id = v["channelId"]
            if ch_id not in upload_ids:
                ch = channel_info.get(ch_id)
                if not ch or not ch.get("uploads"):
                    no_baseline += 1
                    continue
                upload_ids[ch_id] = yt.uploads(ch["uploads"])
                missing = [i for i in upload_ids[ch_id][:SCAN_N] if i not in stats]
                stats.update(yt.videos(missing))
            fmt = fmt_of(v)
            usable = [stats[i] for i in upload_ids[ch_id][:SCAN_N]
                      if i != vid and i in stats and stats[i]["views"] is not None
                      and not stats[i]["live"]]
            # Like with like: same-format uploads first; mixed only as a fallback.
            pool = [u["views"] for u in usable if fmt_of(u) == fmt][:BASELINE_N]
            base_fmt, item_note = fmt, None
            if len(pool) < SAME_FORMAT_MIN:
                pool = [u["views"] for u in usable][:BASELINE_N]
                base_fmt = "mixed"
                item_note = (f"channel has fewer than {SAME_FORMAT_MIN} recent {fmt} uploads; "
                             "baseline mixes shorts and long videos, so the ratio is less reliable")
            med = common.median(pool)
            if not med or len(pool) < 3:
                no_baseline += 1
                continue
            if med < args.min_median:
                low_median += 1
                continue
            r = common.ratio(v["views"], med)
            if r is None or r < args.min_ratio:
                below += 1
                continue
            url = (f"https://www.youtube.com/shorts/{vid}" if fmt == "short"
                   else f"https://www.youtube.com/watch?v={vid}")
            extra = {"note": item_note} if item_note else {}
            if not args.no_paid_flag:
                why = paid_reason(v, (channel_info.get(ch_id) or {}).get("subs"), args)
                if why:
                    extra.update(flag=PAID_FLAG, flag_reason=why)
            items.append(common.make_item(
                url=url, author=v["channelTitle"], title=v["title"],
                published=v["publishedAt"], fmt=fmt,
                views=v["views"], likes=v["likes"], comments=v["comments"], shares=None,
                baseline={"metric": "views", "median": round(med), "n": len(pool), "format": base_fmt},
                ratio_value=r, text=v["description"], **extra,
            ))
    except QuotaExceeded as e:
        stopped = f"YouTube quota hit ({e}); returning what was scored before it"
    except common.HttpError as e:
        stopped = f"YouTube API error: {e}; returning what was scored before it"

    total = len(items)

    def sort_key(i):  # flagged (possible paid views) items go to the bottom, then by ratio
        return (0 if i.get("flag") else 1, i["ratio"] or 0)

    items.sort(key=sort_key, reverse=True)
    flagged_all = sum(1 for i in items if i.get("flag"))
    items = items[: args.max]
    mixed = sum(1 for i in items if (i.get("baseline") or {}).get("format") == "mixed")
    notes.append(f"{len(candidates)} candidates checked; {total} at >= {args.min_ratio:g}x, "
                 f"{below} below {args.min_ratio:g}x dropped"
                 + (f", {len(items)} kept (--max)" if total > len(items) else ""))
    if lang:
        n_lang = lang_dropped["tag"] + lang_dropped["script"]
        notes.append(f"language {lang}: {n_lang} search results dropped as not {lang} "
                     f"({lang_dropped['tag']} by the video's audio/default language tag"
                     + (f", {lang_dropped['script']} by a mostly non-Latin title/channel name"
                        if lang_primary(lang) == "en" else "")
                     + "); search asked for relevanceLanguage=" + lang
                     + "; --channel videos are not filtered; --language any turns it off"
                     + ("; e.g. " + ", ".join(lang_examples[:5]) if lang_examples else ""))
    if subs_dropped:
        notes.append(f"{subs_dropped} search results dropped by the subscriber range")
    if low_median:
        notes.append(f"{low_median} dropped: channel's baseline median under {args.min_median:g} views "
                     "(tiny channels make any video look like an outlier; --min-median 0 keeps them)")
    if excluded:
        notes.append(f"{sum(excluded.values())} search results dropped by the exclude list ("
                     + ", ".join(f"{k} {n}" for k, n in sorted(excluded.items())) + ")")
    if flagged_all:
        kept_flagged = sum(1 for i in items if i.get("flag"))
        notes.append(f"{flagged_all} item(s) flagged \"{PAID_FLAG}\" (very few likes for the views, "
                     f"or views far above the channel's subscribers); sorted to the bottom"
                     + (f", {kept_flagged} of them kept under --max" if kept_flagged != flagged_all else ""))
    if no_baseline:
        notes.append(f"{no_baseline} skipped: channel had too few uploads for a baseline")
    if args.subs_min or args.subs_max is not None:
        notes.append("subscriber range applies to search results only, not to --channel")
    notes.append(f"baseline = median views of the channel's recent uploads of the same format "
                 f"(short <= {SHORT_MAX_S}s vs long; up to {BASELINE_N} found in the last {SCAN_N} uploads)")
    if mixed:
        notes.append(f"{mixed} kept item(s) fell back to a mixed shorts+long baseline "
                     f"(fewer than {SAME_FORMAT_MIN} same-format uploads); see each item's note")
    if stopped:
        notes.append(stopped)
    notes.append(f"quota used: {yt.units} units (of 10,000/day)")
    common.emit(common.build_output("youtube", params, items, notes, sort_key=sort_key), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
