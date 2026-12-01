#!/usr/bin/env python3
"""Preview every layout a brand has, filled with sample text, as one contact sheet.

    python preview.py <brand_dir> [--out <dir>] [--size 1080x1350] [--no-check]

Reads every <brand>/layouts/*.html, works out its fields from the placeholders
({{field}}, {{img:field}}, {{list:field}} and the {{.key}}s inside a list item), and
writes a preview post to --out (default: <brand>/../posts/_preview):

  deck.json        one slide per layout, plus one extra slide per optional picture (and per
                   optional list when the layout also has an optional picture, since those are
                   usually either/or), so "cover" and "cover (with bg)" both show
  assets/          neutral placeholder pictures (SVG; a short grey MP4 for a background video,
                   when ffmpeg is installed)
  build/, out/     the HyperFrames build and the rendered stills; out/contact.jpg is the sheet

Sample text is picked by field name: title-like fields get a headline, body a sentence or
two, lists 3 items, number-like fields a number, keyword a single word. Text fields that are
optional (data-if) are filled too. Then it runs the lint + overflow check (reported, never
fatal; --no-check skips it) and renders stills. It prints which slide shows which layout.

The --out folder is the preview's own: it is cleared on every run (it refuses to touch a
folder with a deck.json it didn't write). Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_deck  # noqa: E402
import render  # noqa: E402

MARKER = ".content-team-preview"

HEADLINES = [
    "A short headline that *stops* the scroll",
    "One idea per slide, said *plainly*",
    "The detail only *you* would notice",
    "What changed after *four* weeks",
    "Taste first. Timer *second*.",
    "The mistake I made for *three* months",
]
BODY = ("A sentence or two of body text sits here. It shows how a real paragraph wraps under "
        "the title at this size.")
LIST_ITEMS = ["**First point:** a short line of detail.",
              "**Second point:** another short line.",
              "**Third point:** the last line, a little longer than the others."]

# exact field names -> sample text (lists of 3 are for list fields / item keys)
NAMED = {
    "kicker": "Section label", "eyebrow": "Section label", "label": "Section label",
    "sub": "A one-line promise of what the post gives them.", "subtitle": "A one-line promise of what the post gives them.",
    "dek": "A one-line promise of what the post gives them.", "standfirst": "A one-line promise of what the post gives them.",
    "lead": "One short sentence that sets up the slide.",
    "quote": "Say the true thing plainly, and say it *first*.",
    "caption": "A caption under the picture, with one *accent* word.",
    "who": "Name Surname", "name": "Name Surname", "author": "Name Surname",
    "role": "what they do", "credit": "@yourhandle", "source": "Source: where this comes from",
    "note": "Example data. Source: where these numbers come from.",
    "follow": "Follow for one of these a week.",
    "offer": "and I'll send you the free one-page guide.",
    "keyword": "Guide", "kw": "Guide", "word": "Guide",
    "prompt": "Comment", "swipe": "Swipe", "cta": "Comment GUIDE",
    "num": "1/5", "mark": "7", "step": "02", "number": "12", "stat": "38%", "percent": "38%", "pct": "38%",
    "value": ["412K", "188K", "96K"], "ratio": ["8.6x", "6.1x", "4.4x"], "score": ["8.6x", "6.1x", "4.4x"],
    "year": "2026", "price": "$49", "count": "12",
    "cols": ["Item", "Value", "Score"], "columns": ["Item", "Value", "Score"], "headers": ["Item", "Value", "Score"],
}
NUMBERISH = ("num", "count", "stat", "number", "mark", "value", "score", "ratio", "pct", "percent", "price",
             "year", "step", "total", "figure")
TITLEISH = ("title", "head", "hook", "headline", "statement", "big", "line")
BODYISH = ("body", "text", "desc", "copy", "para", "content", "detail", "summary", "answer")


def sample_text(name: str, i: int = 0, n_slide: int = 0) -> str:
    key = name.lower()
    v = NAMED.get(key)
    if isinstance(v, list):
        return v[i % len(v)]
    if v is not None:
        return v
    if any(t in key for t in TITLEISH):
        return HEADLINES[(n_slide + i) % len(HEADLINES)]
    if any(t in key for t in BODYISH):
        return BODY
    if any(t in key for t in NUMBERISH):
        return ["12", "7", "3"][i % 3]
    return f"Sample {name.replace('_', ' ').replace('-', ' ')}"


def item_sample(key: str, i: int) -> str:
    k = key.lower()
    if k in ("label", "name", "title", "head", "headline"):
        return ["First row label", "Second row label", "Third row label"][i]
    if k in ("text", "body", "desc", "detail"):
        return LIST_ITEMS[i]
    return sample_text(key, i)


# ---------------------------------------------------------------- reading a layout

PH = re.compile(r"\{\{\s*([^{}]*?)\s*\}\}")


class LayoutFields:
    def __init__(self):
        self.text: list = []          # slide-level text fields, in order
        self.img: list = []           # slide-level picture fields
        self.video: list = []         # slide-level picture fields used as data-bg-video
        self.lists: dict = {}         # list field -> {"plain": bool, "keys": [...], "img": [...]}
        self.optional: set = set()    # fields named in data-if / data-if-not

    def add(self, bucket: list, name: str):
        if name not in bucket:
            bucket.append(name)


def read_layout(html_text: str) -> LayoutFields:
    s = re.sub(r"<!--.*?-->", "", html_text, flags=re.S)
    f = LayoutFields()
    # list templates first, so their {{.key}}s are not taken for slide fields
    spans = []
    for m in re.finditer(r"\{\{\s*list:\s*([^{}\s]+)\s*\}\}", s):
        key = m.group(1)
        info = f.lists.setdefault(key, {"plain": False, "keys": [], "img": []})
        tpl = None
        lt = s.rfind("<", 0, m.start())
        if build_deck.in_tag(s, m.start()):
            tm = build_deck.TAG_RE.match(s, lt)
            if tm and build_deck._attr(tm.group(3), "data-each") is not None:
                tpl = tm
        if tpl is None:
            for tm in build_deck.TAG_RE.finditer(s, m.end()):
                if tm.group(0).startswith("<!--") or tm.group(1):
                    continue
                if build_deck._attr(tm.group(3), "data-each") is not None:
                    tpl = tm
                    break
        if tpl is None:
            continue
        end = build_deck.element_end(s, tpl.start())
        spans.append((tpl.start(), end))
        for pm in PH.finditer(s[tpl.start():end]):
            expr = pm.group(1).strip()
            if expr == ".":
                info["plain"] = True
            elif expr.startswith("img:."):
                if expr[5:] not in info["img"]:
                    info["img"].append(expr[5:])
            elif expr.startswith("."):
                if expr[1:] not in info["keys"]:
                    info["keys"].append(expr[1:])
    inside = lambda pos: any(a <= pos < b for a, b in spans)  # noqa: E731
    for m in PH.finditer(s):
        if inside(m.start()):
            continue
        expr = m.group(1).strip()
        if expr.startswith("list:"):
            continue
        if expr.startswith("img:"):
            name = expr[4:].strip()
            lt = s.rfind("<", 0, m.start())
            tag = s[lt:m.start()]
            if build_deck.in_tag(s, m.start()) and re.search(r"data-bg-video\s*=\s*[\"']?$", tag):
                f.add(f.video, name)
            else:
                f.add(f.img, name)
        elif not expr.startswith("."):
            f.add(f.text, expr)
    for m in build_deck.TAG_RE.finditer(s):
        if m.group(0).startswith("<!--") or m.group(1):
            continue
        for a in ("data-if", "data-if-not"):
            v = build_deck._attr(m.group(3), a)
            if v and not v.strip().startswith("."):
                f.optional.add(v.strip())
                if v.strip() not in f.text and v.strip() not in f.img and v.strip() not in f.video \
                        and v.strip() not in f.lists:
                    f.add(f.text, v.strip())  # a flag field the layout only tests
    return f


# ---------------------------------------------------------------- placeholders

def placeholder_svg(path: Path, label: str) -> None:
    lines = "".join(f'<line x1="{x}" y1="0" x2="{x - 900}" y2="900" />' for x in range(0, 2100, 60))
    path.write_text(f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="900" viewBox="0 0 1200 900">
  <rect width="1200" height="900" fill="#a29d95"/>
  <g stroke="#99938a" stroke-width="14">{lines}</g>
  <rect x="420" y="390" width="360" height="120" rx="8" fill="#d9d5ce"/>
  <text x="600" y="466" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="40"
        letter-spacing="4" fill="#5f5a52">{label.upper()}</text>
</svg>
''', encoding="utf-8")


def placeholder_video(path: Path, size) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    r = subprocess.run([ffmpeg, "-y", "-v", "error", "-f", "lavfi", "-i",
                        f"color=c=0x9a968f:s={size[0]}x{size[1]}:d=2:r=30", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(path)], capture_output=True, text=True)
    return r.returncode == 0 and path.is_file()


# ---------------------------------------------------------------- deck

def slides_for(lid: str, f: LayoutFields, n0: int, assets: Path, size, notes: list) -> list:
    """One base slide (required fields + optional text), plus one per optional picture/list."""
    made = [0]

    def fname(name, ext):
        # one file per use: HyperFrames lint warns when two slides show the very same media file
        made[0] += 1
        return assets / f"{lid}-{made[0]:02d}-{re.sub(r'[^A-Za-z0-9_-]+', '-', name)}.{ext}"

    def img(name):
        p = fname(name, "svg")
        placeholder_svg(p, name)
        return f"assets/{p.name}"

    def vid(name):
        p = fname(name, "mp4")
        if placeholder_video(p, size):
            return f"assets/{p.name}"
        return None

    def list_value(key):
        info = f.lists[key]
        if info["plain"] and not info["keys"] and not info["img"]:
            return [sample_text(key, i) if key.lower() in NAMED else LIST_ITEMS[i] for i in range(3)]
        out = []
        for i in range(3):
            item = {k: item_sample(k, i) for k in info["keys"]}
            for k in info["img"]:
                item[k] = img(f"{key}-{k}")
            out.append(item)
        return out

    base, rich = {}, []
    for name in f.text:
        base[name] = sample_text(name, 0, n0)
    for name in f.img:
        if name in f.optional:
            rich.append(("img", name))
        else:
            base[name] = img(name)
    for name in f.video:
        if name in f.optional:
            rich.append(("video", name))
        else:
            v = vid(name)
            if v is None:
                notes.append(f"{lid}: needs a background video and ffmpeg is not installed to make a "
                             f"placeholder one; layout skipped")
                return []
            base[name] = v
    has_opt_media = any(n in f.optional for n in f.img + f.video)
    for key in f.lists:
        # an optional list is a variant only when the layout also has an optional picture
        # (they are usually either/or, like point's image or items); otherwise it is shown in the base
        if key in f.optional and has_opt_media:
            rich.append(("list", key))
        else:
            base[key] = list_value(key)
    slides = [{"layout": lid, "fields": dict(base)}]
    for kind, name in rich:
        fields = dict(base)
        if kind == "img":
            fields[name] = img(name)
        elif kind == "list":
            fields[name] = list_value(name)
        else:
            v = vid(name)
            if v is None:
                notes.append(f"{lid}: optional background video '{name}' not previewed (no ffmpeg)")
                continue
            fields[name] = v
        slides.append({"layout": lid, "fields": fields, "_variant": f"with {name}"})
    return slides


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render a preview deck of every layout in a brand folder.")
    ap.add_argument("brand_dir")
    ap.add_argument("--out", help="preview post folder (default: <brand>/../posts/_preview)")
    ap.add_argument("--size", default="1080x1350", help="WxH, e.g. 1080x1350 (default), 1080x1920, 1080x1080")
    ap.add_argument("--no-check", action="store_true", help="skip the lint + overflow check")
    a = ap.parse_args(argv)

    brand = Path(a.brand_dir).resolve()
    if not (brand / "layouts").is_dir():
        print(f"preview: {brand} has no layouts/ folder", file=sys.stderr)
        return 2
    m = re.fullmatch(r"\s*(\d+)\s*[xX]\s*(\d+)\s*", a.size)
    if not m:
        print(f"preview: --size must look like 1080x1350, got {a.size!r}", file=sys.stderr)
        return 2
    size = [int(m.group(1)), int(m.group(2))]
    out = Path(a.out).resolve() if a.out else (brand.parent / "posts" / "_preview").resolve()
    if out.exists() and (out / "deck.json").exists() and not (out / MARKER).exists():
        print(f"preview: {out} already holds a deck.json this script didn't write; pick another --out",
              file=sys.stderr)
        return 2
    for child in ("deck.json", "assets", "build", "out"):
        p = out / child
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text("Made by preview.py; cleared on every run.\n", encoding="utf-8")

    notes: list = []
    slides: list = []
    for lpath in sorted((brand / "layouts").glob("*.html")):
        try:
            f = read_layout(lpath.read_text(encoding="utf-8"))
        except build_deck.BuildError as e:
            notes.append(f"{lpath.stem}: could not read the layout ({e}); skipped")
            continue
        slides += slides_for(lpath.stem, f, len(slides), assets, size, notes)
    if not slides:
        print("preview: no layouts to preview", file=sys.stderr)
        return 1
    labels = [s["layout"] + (f" ({s.pop('_variant')})" if "_variant" in s else "") for s in slides]
    deck = {"size": size, "seconds": 7, "output": "stills", "slides": slides}
    (out / "deck.json").write_text(json.dumps(deck, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    try:
        build_deck.build(out, str(brand))
        if not a.no_check:
            build_deck.run_lint(out / "build")
            build_deck.run_overflow(out / "build")
    except build_deck.BuildError as e:
        print(f"preview: error: {e}", file=sys.stderr)
        return 1
    code = render.main([str(out), "--stills", "--no-build", "--brand", str(brand)])
    print("\nPreview slides:")
    for i, lab in enumerate(labels, 1):
        print(f"  {i:2d}. {lab}")
    for n in notes:
        print(f"  note: {n}")
    sheet = out / "out" / "contact.jpg"
    if sheet.is_file():
        print(f"\ncontact sheet: {sheet}")
    return code


if __name__ == "__main__":
    sys.exit(main())
