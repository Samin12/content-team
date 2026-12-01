"""Writes docs/banner/index.html: the README header, five pixel Claude guides as the team, in the sky style.
Pixel grids are inline so this runs on its own. Render: npx hyperframes@0.9.13 snapshot docs/banner --at 0.5 --no-end"""
import pathlib

PAL = {'#': '#d97757', 'e': '#191919', 'k': '#191919', 'g': '#9a958c', 'w': '#ffffff', 'b': '#8a5a36',
       'o': '#ff6a3d', 'c': '#e8e4da', 's': '#c8c3b8', 'd': '#0d0c0b', 'n': '#1d2b53', 'l': '#9fd3ff',
       'G': '#63c74d', 'y': '#ffd400', 'f': '#fffaf0', 'r': '#e8531e'}

POSES = {
 'lookur': ['..##########..', '..####e##e##..', '..##########..', '############..', '..##########..',
            '..##########..', '...#.#..#.#...', '...#.#..#.#...'],
 'typea':  ['..##########..', '..###e###e##..', '..###e###e##..', '..##########..', '##############',
            '..##########..', '...#.#..#.#...', '...#.#..#.#...'],
 'point':  ['..##########....', '..##e####e##....', '..##e####e######', '..##########....', '############....',
            '..##########....', '...#.#..#.#.....', '...#.#..#.#.....'],
 'hold':   ['..#.......#...', '..#.......#...', '..##########..', '..##e####e##..', '..##e####e##..',
            '..##########..', '..##########..', '..##########..', '...#.#..#.#...', '...#.#..#.#...'],
 'hamup':  ['..............ggg', '..............ggg', '...............b.', '..............b..', '.............#...',
            '............#....', '..##########.....', '..##e####e##.....', '..##e####e##.....', '############.....',
            '..##########.....', '...#.#..#.#......', '...#.#..#.#......'],
}
MAG = ['..kkkk..', '.kllllk.', 'kllwlllk', 'kllllllk', 'kllllllk', '.kllllk.', '..kkkkb.', '......bb', '.......b']
KEYS = ['gggggggggggggg', 'gfkfkfkfkfkfkg', 'gkfkfkfkfkfkfg', 'gffkkkkkkkkffg', 'gggggggggggggg']
LAYOUT = ['nnnnnnnnnn', 'nrrrrrrrrn', 'nffffffffn', 'nfllnfffff', 'nfllnfgggn', 'nfllnffffn', 'nfllnfgggn', 'nnnnnnnnnn']
PIC = ['nnnnnnnnnnnn', 'nllllllllyln', 'nlllllllllln', 'nlllGlllllln', 'nllGGGllGlln', 'nlGGGGGGGGln', 'nGGGGGGGGGGn', 'nnnnnnnnnnnn']
CLOUD = ["....wwww......", "..wwwwwwww....", ".wwwwwwwwwwww.", "wwwwwwwwwwwwww", "wwwwwwwwwwwwww", ".ssssssssssss."]
CPAL = {'w': '#ffffff', 's': '#cfe3ff'}


def svg(rows, px, pal=PAL, extra=""):
    w, h = max(len(r) for r in rows) * px, len(rows) * px
    rects = "".join(f'<rect x="{c*px}" y="{r*px}" width="{px}" height="{px}" fill="{pal[ch]}"/>'
                    for r, line in enumerate(rows) for c, ch in enumerate(line) if ch in pal)
    return f'<svg width="{w}" height="{h}" shape-rendering="crispEdges" {extra}>{rects}</svg>'


STEP = ("polygon(0 12px,6px 12px,6px 6px,12px 6px,12px 0,calc(100% - 12px) 0,calc(100% - 12px) 6px,calc(100% - 6px) 6px,"
        "calc(100% - 6px) 12px,100% 12px,100% calc(100% - 12px),calc(100% - 6px) calc(100% - 12px),calc(100% - 6px) calc(100% - 6px),"
        "calc(100% - 12px) calc(100% - 6px),calc(100% - 12px) 100%,12px 100%,12px calc(100% - 6px),6px calc(100% - 6px),"
        "6px calc(100% - 12px),0 calc(100% - 12px))")

ROLES = [  # kicker, name, line, hands off, you approve?, guide pose, prop, prop px, prop offset (x, y from guide's top-left)
    ("01", "Research", "What beat its creator's normal this week. Links + real numbers.", "research.md", True, 'lookur', MAG, 13, (176, -96)),
    ("02", "Copywriter", "Hooks, slides and caption in your voice. Nothing made up.", "copy.md", True, 'typea', KEYS, 14, (8, 92)),
    ("03", "Creative<br>Director", "A layout and a visual per slide, in your look.", "plan.md", False, 'point', LAYOUT, 15, (262, -12)),
    ("04", "AI<br>Director", "Images in one style you picked. Optional.", "assets/", False, 'hold', PIC, 15, (4, -128)),
    ("05", "Editor", "Renders the carousel in code, checks every slide.", "slides + caption", True, 'hamup', None, 0, (0, 0)),
]

W, H, FLOOR = 2400, 1260, 1070
GPX = 15  # guide pixel size
COLW, GAP, X0 = 404, 46, 110

cols = []
for i, (num, name, line, out, ok, pose, prop, ppx, (px_, py_)) in enumerate(ROLES):
    x = X0 + i * (COLW + GAP)
    g = POSES[pose]
    gw, gh = max(len(r) for r in g) * GPX, len(g) * GPX
    gx = x + (COLW - 14 * GPX) // 2
    gy = FLOOR - gh
    prop_html = ""
    if prop:
        prop_html = f'<div class="prop" style="left:{gx + px_}px;top:{gy + py_}px">{svg(prop, ppx)}</div>'
    approve = '<div class="ok">YOU APPROVE</div>' if ok else ''
    cols.append(f'''
  <div class="card" style="left:{x}px">{approve}
    <div class="kick">{num}</div>
    <div class="name">{name}</div>
    <div class="line">{line}</div>
    <div class="file">{out}</div>
  </div>
  <div class="guide" style="left:{gx}px;top:{gy}px">{svg(g, GPX)}</div>{prop_html}''')
    if i < 4:
        ax = x + COLW + 4
        cols.append(f'<div class="arrow" style="left:{ax}px">{svg(["n.....", "nn....", "nnn...", "nnnn..", "nnn...", "nn....", "n....."], 6)}</div>')

clouds = "".join(f'<div class="cl" style="left:{cx}px;top:{cy}px;transform:scale({s})">{svg(CLOUD, 12, CPAL)}</div>'
                 for cx, cy, s in [(1290, 60, 1.1), (1580, 190, .8), (2190, 70, 1.0), (-40, 760, .9), (2260, 700, .8), (760, 40, .7)])

html = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<script src="gsap.min.js"></script>
<style>
  @font-face {{ font-family:"Jersey 15"; src:url("fonts/jersey-15-latin-400-normal.woff2") format("woff2"); }}
  @font-face {{ font-family:"Hanken Grotesk"; font-weight:600; src:url("fonts/hanken-grotesk-latin-600-normal.woff2") format("woff2"); }}
  @font-face {{ font-family:"Hanken Grotesk"; font-weight:700; src:url("fonts/hanken-grotesk-latin-700-normal.woff2") format("woff2"); }}
  @font-face {{ font-family:"JetBrains Mono"; font-weight:700; src:url("fonts/jetbrains-mono-latin-700-normal.woff2") format("woff2"); }}
  @font-face {{ font-family:"JetBrains Mono"; font-weight:800; src:url("fonts/jetbrains-mono-latin-800-normal.woff2") format("woff2"); }}
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  html, body {{ width:{W}px; height:{H}px; overflow:hidden; }}
  #root {{ position:relative; width:{W}px; height:{H}px; overflow:hidden;
    background:linear-gradient(180deg,#5d9bf7 0 26%,#6fa8ff 26% 54%,#82b6ff 54% 76%,#97c3ff 76%); }}
  .cl {{ position:absolute; transform-origin:0 0; }}
  .title {{ position:absolute; left:96px; top:70px; font:400 132px/1 "Jersey 15"; color:#1d2b53; background:#fff;
    border-bottom:16px solid #cfe3ff; padding:26px 48px 18px; clip-path:{STEP}; }}
  .title span {{ color:#e8531e; }}
  .tag {{ position:absolute; right:110px; top:96px; font:400 60px/1 "Jersey 15"; color:#1d2b53; background:#fff;
    border-bottom:12px solid #cfe3ff; padding:20px 34px 14px; clip-path:{STEP}; }}
  .tag span {{ color:#e8531e; }}
  .card {{ position:absolute; top:322px; width:{COLW}px; height:410px; background:#fffaf0; border:6px solid #fffaf0;
    outline:4px solid #1d2b53; box-shadow:14px 14px 0 rgba(29,43,83,.4); padding:30px 34px 30px; display:flex; flex-direction:column; }}
  .ok {{ position:absolute; top:-24px; right:26px; font:800 22px/1 "JetBrains Mono"; letter-spacing:.06em; color:#fffaf0;
    background:#e8531e; padding:9px 12px; box-shadow:4px 4px 0 #1d2b53; }}
  .kick {{ font:800 28px/1 "JetBrains Mono"; color:#e8531e; letter-spacing:.04em; }}
  .name {{ font:400 72px/.9 "Jersey 15"; color:#1d2b53; margin-top:10px; display:flex; align-items:flex-start; }}
  .line {{ font:600 30px/1.3 "Hanken Grotesk"; color:#5b6890; margin-top:18px; }}
  .file {{ margin-top:auto; align-self:flex-start; font:700 24px/1 "JetBrains Mono"; color:#1d2b53; border:3px solid #1d2b53; padding:10px 14px; }}
  .arrow {{ position:absolute; top:505px; z-index:5; }}
  .guide, .prop {{ position:absolute; }}
  .floor {{ position:absolute; left:0; right:0; top:{FLOOR}px; bottom:0;
    background:linear-gradient(#63c74d,#63c74d) 0 0/100% 18px no-repeat, linear-gradient(#3e8948,#3e8948) 0 18px/100% 8px no-repeat,
      repeating-linear-gradient(90deg,#c97c43 0 70px,#a35b2c 70px 76px); }}
  .brand {{ position:absolute; left:50%; top:{FLOOR + 64}px; transform:translateX(-50%); white-space:nowrap;
    font:700 34px/1 "JetBrains Mono"; color:#1d2b53; background:#fffaf0; padding:18px 30px; box-shadow:6px 6px 0 #1d2b53; }}
  .brand b {{ color:#e8531e; font-weight:800; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="1" data-width="{W}" data-height="{H}" data-fps="30">
  {clouds}
  <div class="title">Your content <span>team</span></div>
  <div class="tag">5 roles. <span>1</span> brand file.</div>
  {"".join(cols)}
  <div class="floor"></div>
  <div class="brand">ALL FIVE READ <b>brand.md</b> · your voice · your look · who you watch · your offer</div>
</div>
<script>
  const tl = gsap.timeline({{ paused:true }}); tl.set('#root', {{ opacity:1 }}, 0.99);
  window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = tl;
</script>
</body>
</html>
'''
pathlib.Path(__file__).with_name("index.html").write_text(html, encoding="utf-8")
print("wrote index.html")
