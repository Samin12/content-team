"""What's moving on X: real posts about a topic, found by xAI's Grok with its
built-in X search tool.

Uses the xAI Responses API (key: XAI_API_KEY). One API call per run, usually a
few cents.

  python x.py --topic espresso --days 7 --max 15 --out x.json

All topics (and --account handles, if given) go into one request. Grok searches X
and returns a JSON list of posts; anything without a real x.com status link is
dropped. Metrics come from Grok's search results and may be approximate.
There is no per-author baseline, so ratio is null; items are sorted by
likes + 2 x reposts. --language (default "en", "any" = off) asks Grok for posts in
that language only; it is a prompt hint, not a hard filter.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

import common

URL = "https://api.x.ai/v1/responses"
# grok-4.3 is in GET /v1/models (checked 2026-12-01) and is what the old "grok-4-1-fast" alias is
# served as, so it is the fast, cheap tier with X search (about 5 cents a run). If it is ever
# rejected, the next ones are tried (at most 3 calls in all).
DEFAULT_MODEL = "grok-4.3"
FALLBACK_MODELS = ["grok-4.20-non-reasoning", "grok-4-1-fast", "grok-4"]
STATUS_RE = re.compile(r"https?://(?:www\.|mobile\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status(?:es)?/(\d+)", re.I)

PROMPT = """Search X for the posts getting the most engagement about: {topics}.
{accounts_line}{language_line}Only posts from {from_date} to {to_date}.

Run several X searches, not just one: the topic itself, close phrasings people actually use, and
engagement filters such as "<topic> min_faves:100", so you find the posts people engaged with most.
Then pick up to {n} real posts you actually saw in your X search results, highest engagement first.
Return ONLY a JSON array, no other text, no markdown fences. Each element:
{{"url": "https://x.com/<handle>/status/<id>", "author": "<handle>", "text": "<full post text>",
"likes": <int>, "reposts": <int>, "replies": <int>, "date": "YYYY-MM-DD"}}
Rules: never invent a post or a URL; copy the status URL exactly; use null for a number you did not see.
If you found nothing, return []."""


LANG_NAMES = {"en": "English", "es": "Spanish", "pt": "Portuguese", "fr": "French", "de": "German",
              "it": "Italian", "nl": "Dutch", "ja": "Japanese", "ko": "Korean", "zh": "Chinese",
              "ru": "Russian", "ar": "Arabic", "hi": "Hindi", "id": "Indonesian", "tr": "Turkish",
              "pl": "Polish", "vi": "Vietnamese", "th": "Thai"}


def language_line(lang: str | None) -> str:
    """Prompt hint: only posts written in this language (None = any language)."""
    if not lang:
        return ""
    code = lang.lower().split("-")[0]
    name = LANG_NAMES.get(code, f"the language with code '{lang}'")
    return f"Only posts written in {name}; skip posts in any other language.\n"


def output_text(resp: dict) -> str:
    parts = []
    out = resp.get("output")
    if isinstance(out, str):
        return out
    for block in out or []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "message":
            for c in block.get("content") or []:
                if isinstance(c, dict) and c.get("type") in ("output_text", "text") and c.get("text"):
                    parts.append(c["text"])
        elif block.get("type") in ("output_text", "text") and block.get("text"):
            parts.append(block["text"])
    if not parts and resp.get("output_text"):
        parts.append(resp["output_text"])
    if not parts:
        for ch in resp.get("choices") or []:
            msg = (ch or {}).get("message") or {}
            if msg.get("content"):
                parts.append(msg["content"])
    return "\n".join(parts)


def cited_urls(resp: dict) -> set:
    urls = set()
    for u in resp.get("citations") or []:
        urls.add(u if isinstance(u, str) else (u or {}).get("url", ""))
    for block in resp.get("output") or []:
        if not isinstance(block, dict):
            continue
        for c in block.get("content") or []:
            if not isinstance(c, dict):
                continue
            for a in c.get("annotations") or []:
                if isinstance(a, dict) and a.get("url"):
                    urls.add(a["url"])
    ids = set()
    for u in urls:
        m = STATUS_RE.search(u or "")
        if m:
            ids.add(m.group(2))
    return ids


def find_json_list(text: str) -> list:
    """Pull the post list out of model text: plain JSON, fenced JSON, an
    {"items": [...]} object, or the first balanced [...] block."""
    text = (text or "").strip()
    candidates = [text]
    candidates += re.findall(r"```(?:json)?\s*([\s\S]*?)```", text)
    for cand in candidates:
        try:
            val = json.loads(cand)
        except ValueError:
            continue
        if isinstance(val, dict):
            val = val.get("items") or val.get("posts") or []
        if isinstance(val, list):
            return val
    # scan for balanced brackets
    for start in [m.start() for m in re.finditer(r"\[", text)]:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue
            if ch == '"':
                in_str = True
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    try:
                        val = json.loads(text[start:i + 1])
                    except ValueError:
                        break
                    if isinstance(val, list) and (not val or isinstance(val[0], dict)):
                        return val
                    break
    return []


def ask(key: str, model: str, prompt: str, from_date: str, to_date: str, accounts: list):
    tool = {"type": "x_search", "from_date": from_date, "to_date": to_date}
    if accounts:
        tool["allowed_x_handles"] = accounts[:10]
    payload = {"model": model, "input": [{"role": "user", "content": prompt}], "tools": [tool]}
    return common.post_json(URL, payload, {"Authorization": f"Bearer {key}"}, timeout=180)


def main() -> int:
    common.force_utf8()
    ap = argparse.ArgumentParser(description="Top X posts about a topic, via xAI Grok's X search.")
    ap.add_argument("--topic", action="append", default=[], help="topic (repeatable)")
    ap.add_argument("--account", action="append", default=[], help="X handle to focus on (repeatable, optional)")
    ap.add_argument("--days", type=float, default=7)
    ap.add_argument("--max", type=int, default=15)
    ap.add_argument("--language", default="en",
                    help='only posts in this language (ISO code, default "en"; "any" = off); a prompt hint')
    ap.add_argument("--model", default=DEFAULT_MODEL, help=argparse.SUPPRESS)
    ap.add_argument("--out")
    args = ap.parse_args()
    topics = [t.strip() for t in args.topic if t.strip()]
    accounts = [common.clean_handle(a) for a in args.account]
    accounts = [a for a in dict.fromkeys(accounts) if a]
    if not topics and not accounts:
        ap.error("give at least one --topic (or --account)")
    if args.days <= 0 or args.max <= 0:
        ap.error("--days and --max must be positive")
    lang = (args.language or "").strip()
    if lang.lower() in ("any", "all", "off", "none", ""):
        lang = None
    elif not re.match(r"^[a-z]{2,3}(?:-[a-z0-9]{2,8})*$", lang, re.I):
        ap.error('--language must be a language code like "en", "es" or "pt-BR", or "any"')

    params = {"topic": topics, "account": accounts, "days": args.days, "max": args.max,
              "language": lang or "any"}
    notes: list = []
    items: list = []
    key = common.get_key("XAI_API_KEY")
    if not key:
        notes.append("skipped: XAI_API_KEY not set (add it to ~/.content-team/.env)")
        common.emit(common.build_output("x", params, [], notes), args.out)
        return 0

    now = common.now_utc()
    from_date = common.days_ago(args.days).strftime("%Y-%m-%d")
    to_date = now.strftime("%Y-%m-%d")
    accounts_line = (f"Focus on posts by these accounts: {', '.join('@' + a for a in accounts)}.\n"
                     if accounts else "")
    prompt = PROMPT.format(topics="; ".join(topics) or "anything they post",
                           accounts_line=accounts_line, language_line=language_line(lang),
                           from_date=from_date,
                           to_date=to_date, n=args.max)

    resp, model_used, calls = None, None, 0
    for model in [args.model] + [m for m in FALLBACK_MODELS if m != args.model]:
        try:
            calls += 1
            resp = ask(key, model, prompt, from_date, to_date, accounts)
            model_used = model
            break
        except common.HttpError as e:
            msg = str(e).lower()
            if e.status in (400, 404) and "model" in msg and calls < 3:
                notes.append(f"model {model} rejected; trying the next one")
                continue
            if e.status in (400, 422) and accounts and "handle" in msg:
                notes.append("account filter rejected; retrying with accounts in the prompt only")
                accounts = []
                try:
                    calls += 1
                    resp = ask(key, model, prompt, from_date, to_date, [])
                    model_used = model
                except common.HttpError as e2:
                    notes.append(f"xAI error: {e2}")
                break
            notes.append(f"xAI error: {e}")
            break

    if resp is not None:
        text = output_text(resp)
        raw_list = find_json_list(text)
        if not raw_list and text:
            notes.append("could not find a JSON list in Grok's answer: " + common.trim(text, 200))
        cited = cited_urls(resp)
        seen, no_url, verified = set(), 0, 0
        for raw in raw_list:
            if not isinstance(raw, dict):
                continue
            m = STATUS_RE.search(str(raw.get("url") or ""))
            if not m:
                no_url += 1
                continue
            handle, sid = m.group(1), m.group(2)
            if sid in seen:
                continue
            seen.add(sid)
            if sid in cited:
                verified += 1
            date = common.parse_iso(str(raw.get("date") or ""))
            text_ = str(raw.get("text") or "")
            items.append(common.make_item(
                url=f"https://x.com/{handle}/status/{sid}",
                author="@" + (common.clean_handle(str(raw.get("author") or "")) or handle),
                title=common.first_line(text_),
                published=common.iso(date) if date else None,
                fmt="post",
                views=common.to_int(raw.get("views")),
                likes=common.to_int(raw.get("likes")),
                comments=common.to_int(raw.get("replies")),
                shares=common.to_int(raw.get("reposts")),
                baseline=None, ratio_value=None, text=text_,
            ))
        if no_url:
            notes.append(f"{no_url} posts dropped: no x.com status link")
        if items:
            notes.append(f"{verified} of {len(items)} post links also appear in the search citations"
                         if cited else "the response carried no citations to cross-check links against")
        usage = resp.get("usage") or {}
        bits = []
        for k in ("input_tokens", "output_tokens"):
            if usage.get(k) is not None:
                bits.append(f"{k.replace('_', ' ')} {usage[k]}")
        tools_used = (usage.get("server_side_tool_usage_details") or {})
        if isinstance(tools_used, dict) and tools_used:
            bits.append("tool calls " + ", ".join(f"{k} {v}" for k, v in tools_used.items() if v))
        if usage.get("cost_in_usd_ticks"):
            bits.append(f"cost about ${usage['cost_in_usd_ticks'] / 1e10:.3f}")
        served = resp.get("model")
        if served and served != model_used:
            model_used = f"{model_used} (served as {served})"
        notes.append(f"model {model_used}; {calls} xAI call(s)" + ("; " + "; ".join(bits) if bits else ""))

    def sort_key(i):
        m = i["metrics"]
        return (m.get("likes") or 0) + 2 * (m.get("shares") or 0)

    items.sort(key=sort_key, reverse=True)
    items = items[: args.max]
    notes.append("metrics come from Grok's X search and may be approximate; shares = reposts, comments = replies")
    common.emit(common.build_output("x", params, items, notes, sort_key=sort_key), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
