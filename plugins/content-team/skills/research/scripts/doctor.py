"""Check that research is ready to run: keys set, keys working, Reddit/HN reachable.

  python doctor.py

Live checks are the cheapest each service offers:
  YouTube        videos.list for one video id     1 quota unit (free)
  ScrapeCreators /v1/account/credit-balance       0 credits (free), shows credits left
  xAI            GET /v1/models                   free
  Reddit, HN     one small public request         free
Prints a plain-text table. Exit code is always 0.
"""

from __future__ import annotations

import sys

import common
from x import DEFAULT_MODEL as DEFAULT_X_MODEL

YT_TEST_ID = "jNQXAC9IVRw"  # "Me at the zoo", the first YouTube video; it will not go away


def check_youtube(key: str) -> tuple:
    try:
        data = common.get_json("https://www.googleapis.com/youtube/v3/videos",
                               {"part": "id", "id": YT_TEST_ID, "key": key}, timeout=20)
        if data.get("items"):
            return "ok", "key works (1 quota unit used)"
        return "warn", "key accepted but the test video was not returned"
    except common.HttpError as e:
        reason = ""
        if isinstance(e.body, dict):
            try:
                reason = e.body["error"]["errors"][0]["reason"]
            except (KeyError, IndexError, TypeError):
                reason = ""
        if reason in ("quotaExceeded", "dailyLimitExceeded"):
            return "warn", "key works but today's quota is used up (resets at midnight Pacific)"
        if e.status in (400, 403):
            return "FAIL", f"key rejected ({reason or e.status}); is YouTube Data API v3 enabled for it?"
        return "FAIL", str(e)


def check_scrapecreators(key: str) -> tuple:
    try:
        data = common.get_json("https://api.scrapecreators.com/v1/account/credit-balance",
                               headers={"x-api-key": key}, timeout=20)
        credits = data.get("creditCount", data.get("credits_remaining"))
        if credits is None:
            return "warn", "key accepted, credit count not in the reply"
        status = "ok" if credits and credits > 20 else "warn"
        return status, f"key works, {credits} credits left (this check is free)"
    except common.HttpError as e:
        if e.status in (401, 403):
            return "FAIL", "key rejected"
        return "FAIL", str(e)


def check_xai(key: str) -> tuple:
    try:
        data = common.get_json("https://api.x.ai/v1/models",
                               headers={"Authorization": f"Bearer {key}"}, timeout=20)
        models = [m for m in data.get("data") or [] if isinstance(m, dict)]
        want = DEFAULT_X_MODEL
        target = None
        for m in models:
            if m.get("id") == want or want in (m.get("aliases") or []):
                target = m.get("id")
        return "ok", (f"key works, {len(models)} models; "
                      + ((f"x.py's model {want}" + (f" -> {target}" if target != want else "") + " is listed")
                         if target else
                         f"x.py's model {want} is not in the list (the API may still accept it; "
                         "x.py falls back to another model if it is rejected)"))
    except common.HttpError as e:
        if e.status in (400, 401, 403):
            return "FAIL", "key rejected"
        return "FAIL", str(e)


def check_reddit() -> tuple:
    ua = {"User-Agent": "content-team-research/0.1 (Reddit research script for creators)"}
    tried = []
    for url in ("https://www.reddit.com/r/espresso/top.json", "https://old.reddit.com/r/espresso/top.json"):
        try:
            data = common.get_json(url, {"t": "week", "limit": 1}, ua, timeout=20)
            if (data.get("data") or {}).get("children") is not None:
                host = url.split("/")[2]
                return "ok", f"reachable ({host} JSON)"
        except common.HttpError as e:
            tried.append(f"{url.split('/')[2]} {e.status or 'error'}")
    try:
        text = common.get_text("https://www.reddit.com/r/espresso/top/.rss", {"t": "week"}, ua, timeout=20)
        if "<entry" in text:
            return "warn", "JSON blocked (" + ", ".join(tried) + "); RSS works but has no scores"
        tried.append("rss empty")
    except common.HttpError as e:
        tried.append(f"rss {e.status or 'error'}")
    return "FAIL", "blocked from this network (" + ", ".join(tried) + "); HN still works"


def check_hn() -> tuple:
    try:
        data = common.get_json("https://hn.algolia.com/api/v1/search",
                               {"query": "coffee", "tags": "story", "hitsPerPage": 1}, timeout=20)
        return ("ok", "reachable") if "hits" in data else ("warn", "odd reply")
    except common.HttpError as e:
        return "FAIL", str(e)


def main() -> int:
    common.force_utf8()
    rows = []
    env_note = (f"{common.ENV_FILE} found" if common.ENV_FILE.exists()
                else f"{common.ENV_FILE} not found (keys can also come from the environment)")
    checks = [
        ("YOUTUBE_API_KEY", "YouTube outliers", check_youtube),
        ("SCRAPECREATORS_API_KEY", "Instagram + TikTok", check_scrapecreators),
        ("XAI_API_KEY", "X (via Grok)", check_xai),
    ]
    for name, use, fn in checks:
        key = common.get_key(name)
        if not key:
            rows.append((name, use, "missing", "not set; that source will be skipped"))
            continue
        try:
            status, detail = fn(key)
        except Exception as e:  # a doctor never crashes
            status, detail = "FAIL", f"{type(e).__name__}: {e}"
        rows.append((name, use, status, f"set ({common.key_source(name)}); {detail}"))
    for label, use, fn in (("Reddit", "community", check_reddit), ("Hacker News", "community", check_hn)):
        try:
            status, detail = fn()
        except Exception as e:
            status, detail = "FAIL", f"{type(e).__name__}: {e}"
        rows.append((label, use, status, detail))

    w1 = max(len(r[0]) for r in rows)
    w2 = max(len(r[1]) for r in rows)
    print(f"content-team research doctor  (Python {sys.version.split()[0]}; {env_note})\n")
    print(f"{'CHECK':<{w1}}  {'FOR':<{w2}}  {'STATUS':<7}  DETAIL")
    print(f"{'-' * w1}  {'-' * w2}  {'-' * 7}  {'-' * 6}")
    for name, use, status, detail in rows:
        print(f"{name:<{w1}}  {use:<{w2}}  {status:<7}  {detail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
