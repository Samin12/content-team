"""Shared helpers for the content-team research scripts.

Standard library only. Every research script imports this file from the same
folder (scripts are run as `python <script>.py`, so this folder is on sys.path).

What lives here:
  - keys: process environment first, then ~/.content-team/.env
  - HTTP GET/POST JSON with a timeout and one retry on 5xx / timeout
  - the output object every script prints (see CONTRACTS.md)
  - small helpers: median, trimming, dates
"""

from __future__ import annotations

import json
import os
import re
import socket
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

USER_AGENT = "content-team-research/0.1"
ENV_FILE = Path.home() / ".content-team" / ".env"
TEXT_LIMIT = 600


def force_utf8() -> None:
    """Windows consoles default to cp1252; captions are full of emoji."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


# ---------------------------------------------------------------- keys

_env_cache: dict | None = None


def _read_env_file(path: Path = ENV_FILE) -> dict:
    """Simple KEY=VALUE parser. Ignores blank lines, # comments, `export `,
    and surrounding quotes. Never raises."""
    out: dict = {}
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return out
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.lower().startswith("export "):
            line = line[7:].lstrip()
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        elif " #" in value:  # inline comment after an unquoted value
            value = value.split(" #", 1)[0].rstrip()
        if name:
            out[name] = value
    return out


def get_key(name: str) -> str | None:
    """Process environment wins, then ~/.content-team/.env. Empty = missing."""
    global _env_cache
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if _env_cache is None:
        _env_cache = _read_env_file()
    val = (_env_cache.get(name) or "").strip()
    return val or None


def key_source(name: str) -> str | None:
    """Where a key came from: 'environment', the .env path, or None."""
    if os.environ.get(name, "").strip():
        return "environment"
    if (_read_env_file().get(name) or "").strip():
        return str(ENV_FILE)
    return None


# ---------------------------------------------------------------- HTTP

class HttpError(Exception):
    """Non-2xx response or network failure. `status` is None for network errors."""

    def __init__(self, message: str, status: int | None = None, body=None):
        super().__init__(message)
        self.status = status
        self.body = body  # parsed JSON when possible, else text


def _request(method: str, url: str, params: dict | None, headers: dict | None,
             data: bytes | None, timeout: float, parse_json: bool):
    if params:
        clean = {k: v for k, v in params.items() if v is not None}
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(clean, doseq=True)
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    last: HttpError | None = None
    for attempt in range(2):  # one retry on 5xx / timeout / network error
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                raw = res.read()
                text = raw.decode("utf-8", errors="replace")
                if not parse_json:
                    return text
                try:
                    return json.loads(text) if text.strip() else {}
                except ValueError:
                    raise HttpError(f"not JSON from {_host(url)}: {text[:200]}",
                                    status=res.status, body=text[:2000])
        except urllib.error.HTTPError as e:
            try:
                body_text = e.read().decode("utf-8", errors="replace")
            except Exception:
                body_text = ""
            try:
                body = json.loads(body_text)
            except ValueError:
                body = body_text[:2000]
            last = HttpError(f"HTTP {e.code} from {_host(url)}: {_short(body)}",
                             status=e.code, body=body)
            if e.code >= 500 and attempt == 0:
                time.sleep(1.5)
                continue
            raise last
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
            reason = getattr(e, "reason", e)
            last = HttpError(f"network error to {_host(url)}: {reason}")
            if attempt == 0:
                time.sleep(1.5)
                continue
            raise last
    raise last or HttpError("request failed")


def get_json(url: str, params: dict | None = None, headers: dict | None = None,
             timeout: float = 30):
    return _request("GET", url, params, headers, None, timeout, True)


def get_text(url: str, params: dict | None = None, headers: dict | None = None,
             timeout: float = 30) -> str:
    return _request("GET", url, params, headers, None, timeout, False)


def post_json(url: str, payload: dict, headers: dict | None = None, timeout: float = 60):
    hdrs = {"Content-Type": "application/json"}
    if headers:
        hdrs.update(headers)
    data = json.dumps(payload).encode("utf-8")
    return _request("POST", url, None, hdrs, data, timeout, True)


def _host(url: str) -> str:
    return urllib.parse.urlsplit(url).netloc or url[:40]


def _short(body) -> str:
    if isinstance(body, dict):
        err = body.get("error", body.get("message", body))
        if isinstance(err, dict):
            err = err.get("message", err)
        return str(err)[:200]
    return str(body)[:200]


# ---------------------------------------------------------------- dates / text

def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def iso_from_ts(ts) -> str | None:
    try:
        return iso(datetime.fromtimestamp(int(ts), tz=timezone.utc))
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def parse_iso(value) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = datetime.strptime(value.strip()[:10], "%Y-%m-%d")
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def days_ago(days: float) -> datetime:
    return now_utc() - timedelta(days=days)


def trim(text, limit: int = TEXT_LIMIT) -> str:
    if not text:
        return ""
    text = " ".join(str(text).split()) if len(str(text)) > limit else str(text).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def first_line(text, limit: int = 140) -> str:
    for line in str(text or "").splitlines():
        line = line.strip()
        if line:
            return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"
    return ""


def to_int(value) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- stats

def median(values) -> float | None:
    nums = [float(v) for v in values if v is not None]
    if not nums:
        return None
    return float(statistics.median(nums))


def ratio(value, base) -> float | None:
    if value is None or not base:
        return None
    return round(float(value) / float(base), 2)


MIN_OTHERS = 3              # a metric needs this many other posts with a value to have a median
MIN_COMMENTS_FOR_RATIO = 10  # a comments ratio only counts when the post has at least this many


def best_ratio(item_metrics: dict, others: list, metrics=("likes", "comments")) -> dict | None:
    """Ratio of one post against the median of the author's OTHER posts, per metric.

    others: the metrics dicts of the author's other posts (the item itself left out).
    The winning ratio is the largest one. A comments ratio can only win when the post has
    at least MIN_COMMENTS_FOR_RATIO comments (a 2-comment median makes 8 comments look 4x).
    Returns {"ratio", "ratio_by", "ratios", "baseline"} or None when no metric has a baseline."""
    ratios, medians, ns, eligible = {}, {}, {}, {}
    for m in metrics:
        vals = [o.get(m) for o in others if o.get(m) is not None]
        value = item_metrics.get(m)
        med = median(vals)
        if value is None or med is None or len(vals) < MIN_OTHERS:
            continue
        medians[m], ns[m] = round(med), len(vals)
        ratios[m] = ratio(value, max(med, 1))
        if m != "comments" or value >= MIN_COMMENTS_FOR_RATIO:
            eligible[m] = ratios[m]
    if not eligible:
        return None
    by = max(eligible, key=lambda m: (eligible[m], m == "likes"))  # ties go to likes
    return {
        "ratio": eligible[by],
        "ratio_by": by,
        "ratios": ratios,
        "baseline": {"metric": by, "median": medians[by], "n": ns[by], "medians": medians},
    }


def apply_ratio(item: dict, scored: dict | None) -> None:
    """Write best_ratio()'s result onto an item (or nulls when there is none)."""
    if scored is None:
        item["baseline"], item["ratio"] = None, None
        return
    item["baseline"] = scored["baseline"]
    item["ratio"] = scored["ratio"]
    item["ratio_by"] = scored["ratio_by"]
    item["ratios"] = scored["ratios"]


def score_against_own(posts: list, since, metrics=("likes", "comments")) -> tuple:
    """Score one author's fetched posts against that author's own medians.

    posts: dicts made by make_item() plus a private "_dt" (datetime or None).
    For each post and each metric: median of ALL the author's fetched posts except
    that one. ratio = the larger of the per-metric ratios (see best_ratio), so a
    comment-gated post that wins on comments is not missed. Only posts on/after
    `since` are returned. Returns (scored_items, skipped_count)."""
    if isinstance(metrics, str):
        metrics = (metrics,)
    out, skipped = [], 0
    for idx, p in enumerate(posts):
        dt = p.pop("_dt", None)
        if dt is None or dt < since:
            continue
        others = [q["metrics"] for j, q in enumerate(posts) if j != idx]
        scored = best_ratio(p["metrics"], others, metrics)
        if scored is None:
            skipped += 1
        apply_ratio(p, scored)
        out.append(p)
    for p in posts:  # older posts never reached the loop's pop
        p.pop("_dt", None)
    return out, skipped


# ---------------------------------------------------------------- comment gates

# "comment TEAM and I'll send you the guide": the post wins on comments, not likes.
_GATE_UPPER = re.compile(r"(?i:\bcomment(?:ing)?)\s+(?:(?i:the\s+word)\s+)?[\"“'‘]?([A-Z][A-Z0-9]{1,24})\b")
_GATE_QUOTED = re.compile(r"(?i)\b(?:comment(?:ing)?|reply(?:\s+with)?)\s+(?:the\s+word\s+)?"
                          r"[\"“'‘]([^\"”'’\s]{2,25})[\"”'’]")
# "type GUIDE in the comments", "drop 'AI' below"
_GATE_TYPE = re.compile(r"(?i:\b(?:type|drop|write|leave|say))\s+[\"“'‘]?([A-Za-z0-9]{2,25})[\"”'’]?\s+"
                        r"(?i:(?:in|into|under|below)\b[^.\n]{0,20}?comments?|below)")
_GATE_WORD = re.compile(r"(?i)\bcomment(?:ing)?\s+(?:the\s+)?(?:word|keyword)\b\s*[:\-]?\s*[\"“'‘]?([A-Za-z0-9]{2,25})?")
_GATE_NOT = {"BELOW", "DOWN", "YOUR", "WHAT", "WHICH", "THE", "AND", "IF", "ON", "IN", "FOR", "WITH", "ME",
             "HERE", "IT", "THIS", "THAT", "ANY", "ALL", "SECTION", "OR", "TO", "AN"}


def comment_gate(text) -> tuple:
    """(True, keyword-or-None) when a caption asks people to comment a word to get
    something; (False, None) otherwise. Upper-case keywords count only when the
    caption itself isn't shouting in capitals."""
    t = str(text or "")
    if not t:
        return False, None
    m = _GATE_QUOTED.search(t)
    if m:
        return True, m.group(1)
    m = _GATE_WORD.search(t)
    if m:
        return True, m.group(1)
    for m in _GATE_TYPE.finditer(t):
        word = m.group(1)
        quoted = t[m.start(1) - 1] in "\"“'‘"
        if (quoted or word.isupper()) and word.upper() not in _GATE_NOT:
            return True, word
    letters = [c for c in t if c.isalpha()]
    shouting = bool(letters) and sum(c.isupper() for c in letters) / len(letters) > 0.6
    if not shouting:
        for m in _GATE_UPPER.finditer(t):
            if m.group(1) not in _GATE_NOT:
                return True, m.group(1)
    return False, None


def mark_comment_gate(item: dict, full_text=None) -> bool:
    """Set item["comment_gate"] = True (+ "gate_word") when its caption is comment-gated.
    Pass the untrimmed caption when there is one: the ask is usually at the end, past
    the 600 characters kept in item["text"]."""
    gated, word = comment_gate(item.get("text") if full_text is None else full_text)
    if gated:
        item["comment_gate"] = True
        if word:
            item["gate_word"] = word
    return gated


# ---------------------------------------------------------------- hand-recorded values

_NUM_RE = re.compile(r"^([0-9][0-9.,\s]*)\s*([kmb]|mil|mn|thousand|million|billion)?$", re.I)
_MULT = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mil": 1e6, "mn": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9}


def parse_count(value) -> int | None:
    """'1.2K' -> 1200, '3,900' -> 3900, '2.1M' -> 2100000, '1,2K' -> 1200, '3.900' -> 3900,
    12 -> 12. A trailing word ('likes', 'views') is ignored. None/'' -> None.
    Raises ValueError when it isn't a count."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"not a count: {value!r}")
    if isinstance(value, (int, float)):
        if value < 0:
            raise ValueError(f"negative: {value!r}")
        return int(value)
    s = str(value).strip().lower().replace("\u00a0", " ")
    if s in ("", "-", "—", "n/a", "na", "none", "null", "hidden", "?"):
        return None
    s = re.sub(r"\s+(likes?|views?|plays?|comments?|replies|reposts?|shares?|points?|upvotes?|pts)$", "", s)
    m = _NUM_RE.match(s)
    if not m:
        raise ValueError(f"not a count: {value!r}")
    num, suffix = m.group(1).replace(" ", ""), (m.group(2) or "").lower()
    try:
        if suffix:
            if re.fullmatch(r"\d+,\d{1,2}", num):  # European decimal comma: 1,2K
                num = num.replace(",", ".")
            return int(round(float(num.replace(",", "")) * _MULT[suffix]))
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", num):  # 3.900 = thousands separator (counts are whole)
            return int(num.replace(".", ""))
        return int(float(num.replace(",", "")))
    except ValueError:
        raise ValueError(f"not a count: {value!r}")


_REL_RE = re.compile(r"^(?:about\s+|~)?(\d+(?:\.\d+)?|an?|one)?\s*"
                     r"(s|secs?|seconds?|m|mins?|minutes?|h|hrs?|hours?|d|days?|w|wks?|weeks?|"
                     r"mo|mos|months?|y|yrs?|years?)\.?(?:\s+ago)?$", re.I)
_REL_DAYS = {"s": 1 / 86400, "m": 1 / 1440, "h": 1 / 24, "d": 1, "w": 7, "mo": 30.44, "y": 365.25}
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def _unit_key(u: str) -> str:
    u = u.lower()
    if u.startswith("mo"):
        return "mo"
    if u == "m" or u.startswith("mi"):
        return "m"   # "30m" is minutes (X, TikTok); months are "mo"
    return u[0]


def parse_when(value, now: datetime | None = None) -> datetime | None:
    """A date as a person reads it off a page -> aware UTC datetime, or None.

    ISO ('2026-11-28', '2026-11-28T10:00Z'), 'Nov 28, 2026', '28 November 2026',
    'Nov 28' (this year, or last year if that would be in the future), '11/28/2026'
    (US order), '2026/11/28', and relative: '3d', '5h', '2w', '1mo', '1y', '30m'
    (minutes), '2 weeks ago', 'an hour ago', 'yesterday', 'today', 'just now'."""
    now = now or now_utc()
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return parse_iso(iso_from_ts(value / 1000 if value > 1e11 else value))
    s = " ".join(str(value).strip().split())
    if not s:
        return None
    low = s.lower().rstrip(".")
    if low.startswith("posted "):
        low = low[7:]
    if low in ("just now", "now", "today", "moments ago", "a moment ago"):
        return now
    if low == "yesterday":
        return now - timedelta(days=1)
    m = _REL_RE.match(low)
    if m:
        qty = m.group(1)
        n = 1.0 if qty in (None, "a", "an", "one") else float(qty)
        return now - timedelta(days=n * _REL_DAYS[_unit_key(m.group(2))])
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        return parse_iso(s)
    m = re.fullmatch(r"(\d{4})[/.](\d{1,2})[/.](\d{1,2})", s)
    if m:
        y, mo, d = (int(x) for x in m.groups())
        return _safe_date(y, mo, d)
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", s)
    if m:
        mo, d, y = (int(x) for x in m.groups())
        return _safe_date(y + 2000 if y < 100 else y, mo, d)
    words = [w for w in re.sub(r"[,.]", " ", low).split() if w not in ("on", "the", "of")]
    mon = day = year = None
    for w in words:
        w2 = re.sub(r"(st|nd|rd|th)$", "", w)
        if w.isalpha() and w[:3] in _MONTHS and mon is None:
            mon = _MONTHS[w[:3]]
        elif w2.isdigit() and len(w2) == 4:
            year = int(w2)
        elif w2.isdigit() and 1 <= int(w2) <= 31 and day is None:
            day = int(w2)
        else:
            return None
    if mon and day:
        if year:
            return _safe_date(year, mon, day)
        dt = _safe_date(now.year, mon, day)
        if dt and dt > now + timedelta(days=1):
            dt = _safe_date(now.year - 1, mon, day)
        return dt
    return None


def _safe_date(y: int, mo: int, d: int) -> datetime | None:
    try:
        return datetime(y, mo, d, tzinfo=timezone.utc)
    except ValueError:
        return None


# ---------------------------------------------------------------- output

def make_item(url, author, title, published, fmt, views=None, likes=None,
              comments=None, shares=None, baseline=None, ratio_value=None,
              text="", **extra) -> dict:
    item = {
        "url": url,
        "author": author or "",
        "title": title or "",
        "published": published,
        "format": fmt,
        "metrics": {"views": views, "likes": likes, "comments": comments, "shares": shares},
        "baseline": baseline,
        "ratio": ratio_value,
        "text": trim(text),
    }
    item.update(extra)
    return item


def score_of(item: dict) -> float:
    """Sort key: ratio when present, else likes (score)."""
    r = item.get("ratio")
    if r is not None:
        return float(r)
    return float((item.get("metrics") or {}).get("likes") or 0)


def build_output(source: str, params: dict, items: list, notes: list,
                 sort_key=None) -> dict:
    items = sorted(items, key=sort_key or score_of, reverse=True)
    return {
        "source": source,
        "ran_at": iso(now_utc()),
        "params": params,
        "items": items,
        "notes": notes,
    }


def emit(obj: dict, out_path: str | None = None) -> None:
    """Write --out (creating folders) and print the JSON to stdout."""
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    if out_path:
        try:
            p = Path(out_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text + "\n", encoding="utf-8")
        except OSError as e:
            obj.setdefault("notes", []).append(f"could not write --out {out_path}: {e}")
            text = json.dumps(obj, ensure_ascii=False, indent=2)
    print(text)


def clean_handle(value: str) -> str:
    """'@name', 'https://www.instagram.com/name/', 'tiktok.com/@name' -> 'name'."""
    v = (value or "").strip()
    if "/" in v:
        parts = [p for p in urllib.parse.urlsplit(v if "://" in v else "https://" + v).path.split("/") if p]
        v = parts[0] if parts else ""
    return v.lstrip("@").strip()
