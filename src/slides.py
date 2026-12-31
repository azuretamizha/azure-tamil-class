"""Render 1920x1080 slides as HTML -> PNG with headless Chrome (correct Tamil shaping).
For every spoken step two images are made: the slide with the focused part highlighted
(plus a pointer), and the same slide zoomed in on that part. Diagrams use Graphviz."""
import html
import json
import pathlib
import re
import shutil
import time
import zipfile

from config import CHANNEL_NAME, ICONS, ICONS_ZIP, KIDS_DIR
from utils import run

W, H = 1920, 1080
ZOOM = 1.8          # maximum zoom; small parts get more zoom, wide parts less
TYPE_LABEL = {"concept": "Concept", "analogy": "Real-life Example", "architecture": "Architecture",
              "scenario": "Real-time Scenario", "portal_steps": "Azure Portal Steps",
              "interview": "Interview Question", "practice": "Practice Task", "quiz": "Quick Quiz",
              "terminal": "Hands-on Command"}
TYPE_COLOR = {"concept": "#0078D4", "analogy": "#107C10", "architecture": "#5C2D91",
              "scenario": "#D83B01", "portal_steps": "#008575", "interview": "#A4262C",
              "practice": "#986F0B", "quiz": "#C239B3", "terminal": "#2B2B2B"}

CSS = f"""
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; }}
body {{ background:#F5F8FC; color:#1B1B1B; font-family:'Noto Sans Tamil','Noto Sans',sans-serif; }}
#stage {{ position:relative; width:{W}px; height:{H}px; transition:none; }}
.top {{ height:90px; background:#0B2A4A; color:#fff; display:flex; align-items:center;
        justify-content:space-between; padding:0 60px; font-size:30px; }}
.brand {{ font-weight:700; letter-spacing:1px; }} .brand span {{ color:#50E6FF; }}
.badge {{ display:inline-block; color:#fff; font-size:28px; font-weight:700; padding:8px 22px;
          border-radius:30px; margin:46px 0 0 80px; }}
h1 {{ display:inline-block; font-size:64px; margin:22px 80px 0 80px; padding:4px 14px;
      line-height:1.2; color:#0B2A4A; border-radius:14px; }}
ul {{ margin:36px 80px 0 110px; font-size:44px; line-height:1.4; list-style:none; }}
li {{ margin-bottom:16px; padding:6px 18px; border-radius:14px; width:fit-content; max-width:100%; }}
li::before {{ content:'▸ '; color:#0078D4; }}
.diagram {{ margin:26px 80px 0 80px; height:640px; display:flex; justify-content:center;
            align-items:center; background:#fff; border-radius:24px; border:2px solid #DDE6F0; }}
.diagram svg {{ max-width:1700px; max-height:600px; }}
.cols {{ display:flex; gap:40px; }} .cols ul {{ flex:1; font-size:38px; margin-right:0; }}
.cols .diagram {{ flex:1.4; margin-left:0; height:600px; }}
.cols .diagram svg {{ max-width:1000px; max-height:560px; }}
.foot {{ position:absolute; bottom:0; width:100%; height:70px; background:#E8EEF6;
         display:flex; align-items:center; padding:0 60px; font-size:26px; color:#44546A; }}
body.dim li:not(.focus), body.dim h1:not(.focus) {{ opacity:.35; }}
body.dim g.node:not(.focus), body.dim g.edge:not(.focus) {{ opacity:.28; }}
g.edge.focus path {{ stroke:#FFB900; stroke-width:6px; }}
g.edge.focus polygon {{ stroke:#FFB900; fill:#FFB900; }}
.term {{ margin:26px 80px 0 80px; height:700px; background:#1E1E1E; border-radius:20px; overflow:hidden;
         box-shadow:0 14px 40px rgba(0,0,0,.35); }}
.tbar {{ height:56px; background:#323233; display:flex; align-items:center; gap:14px; padding:0 24px;
         color:#CCCCCC; font-size:26px; }}
.tbar span {{ width:18px; height:18px; border-radius:50%; background:#FF5F56; }}
.tbar span:nth-child(2) {{ background:#FFBD2E; }} .tbar span:nth-child(3) {{ background:#27C93F; }}
.tbar b {{ margin-left:16px; font-weight:400; }}
.tbody {{ padding:26px 34px; font-family:'DejaVu Sans Mono','Noto Sans Mono','Liberation Mono',monospace;
          font-size:36px; line-height:1.45; color:#E6E6E6; white-space:pre-wrap; word-break:break-all; }}
.tbody .pr {{ color:#27C93F; }} .tbody .out {{ color:#BFD7EA; }}
.tbody .cur {{ background:#E6E6E6; color:#E6E6E6; }}
.pcols {{ display:flex; gap:36px; margin:26px 60px 0 60px; height:640px; }}
.pcols ul {{ flex:0 0 36%; margin:10px 0 0 0; font-size:36px; }}
.shotbox {{ flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center;
            background:#fff; border-radius:22px; border:2px solid #DDE6F0; padding:16px; }}
.shotbox img.shot {{ max-width:100%; max-height:570px; object-fit:contain; border-radius:10px;
                     box-shadow:0 8px 24px rgba(0,0,0,.18); }}
.credit {{ margin-top:10px; font-size:20px; color:#5A6B80; }}
img.shot.focus {{ outline:5px solid #FFB900; }}
li.focus, h1.focus {{ background:#FFF4CE; outline:5px solid #FFB900; }}
g.node.focus path, g.node.focus polygon, g.node.focus ellipse {{ stroke:#FFB900; stroke-width:7px; fill:#FFF4CE; }}
body.dim img.nicon:not(.focus) {{ opacity:.28; }}
img.nicon {{ position:absolute; z-index:3; object-fit:contain; }}
ul.quiz {{ counter-reset:q; }}
ul.quiz li::before {{ counter-increment:q; content:counter(q, upper-alpha) ')  '; color:#C239B3; font-weight:700; }}
ul.quiz li.focus {{ background:#DFF6DD; outline-color:#107C10; }}
ul.quiz li.focus::after {{ content:'  ✅'; }}
.cd {{ position:absolute; right:90px; bottom:120px; width:300px; text-align:center; z-index:5; }}
.cdn {{ width:240px; height:240px; margin:0 auto; border-radius:50%; background:#C239B3; color:#fff;
        font-size:150px; font-weight:700; line-height:240px; box-shadow:0 10px 30px rgba(0,0,0,.25); }}
.cdt {{ margin-top:18px; font-size:34px; font-weight:700; color:#C239B3; }}
#cursor {{ position:absolute; width:64px; height:64px; display:none; z-index:9;
           filter:drop-shadow(3px 4px 3px rgba(0,0,0,.35)); }}
.title {{ background:linear-gradient(135deg,#0B2A4A,#0078D4); color:#fff; height:{H}px;
          display:flex; flex-direction:column; justify-content:center; padding:0 120px; }}
.title .k {{ font-size:40px; color:#50E6FF; font-weight:700; }}
.title .t {{ font-size:84px; font-weight:700; margin:30px 0; line-height:1.25; }}
.title .s {{ font-size:46px; opacity:.9; }}
"""

CURSOR = ("<svg id='cursor' viewBox='0 0 24 24'><path d='M3 2 L3 20 L8 15 L11.5 22 L14.5 20.6 "
          "L11 13.8 L18 13.8 Z' fill='#fff' stroke='#111' stroke-width='1.6' stroke-linejoin='round'/></svg>")

ICON_JS = """<script>
(function(){
  var M = %s, st = document.getElementById('stage'), sr = st.getBoundingClientRect();
  var nodes = document.querySelectorAll('g.node');
  for (var i = 0; i < nodes.length; i++) {
    var t = nodes[i].querySelector('title');
    if (!t) continue;
    var id = t.textContent.trim();
    if (!M[id]) continue;
    var r = nodes[i].getBoundingClientRect(), sz = Math.min(r.height * 0.5, r.width * 0.6, 96);
    var im = document.createElement('img');
    im.className = 'nicon'; im.setAttribute('data-id', id); im.src = M[id];
    im.style.width = sz + 'px'; im.style.height = sz + 'px';
    im.style.left = (r.left - sr.left + (r.width - sz) / 2) + 'px';
    im.style.top = (r.top - sr.top + r.height * 0.1) + 'px';
    st.appendChild(im);
  }
})();
</script>"""

FOCUS_JS = """<script>
(function(){
  var FOCUS = %s, ZOOM = %s, SCALE = %s;
  var el = null;
  if (FOCUS === 'heading') el = document.querySelector('h1');
  else if (FOCUS === 'shot') el = document.querySelector('img.shot');
  else if (FOCUS.indexOf('point:') === 0) el = document.querySelectorAll('li')[parseInt(FOCUS.slice(6)) - 1];
  else if (FOCUS.indexOf('node:') === 0) {
    var id = FOCUS.slice(5), nodes = document.querySelectorAll('g.node');
    for (var i = 0; i < nodes.length; i++) {
      var t = nodes[i].querySelector('title');
      if (t && t.textContent.trim() === id) { el = nodes[i]; break; }
    }
    var ic = document.querySelector('img.nicon[data-id="' + CSS.escape(id) + '"]');
    if (ic) ic.classList.add('focus');
  }
  if (FOCUS.indexOf('flow:') === 0) {
    var ab = FOCUS.slice(5).split('>'), pts = [], all = document.querySelectorAll('g.node');
    for (var k = 0; k < 2; k++) {
      for (var j = 0; j < all.length; j++) {
        var tt = all[j].querySelector('title');
        if (tt && tt.textContent.trim() === ab[k]) {
          all[j].classList.add('focus');
          var ik = document.querySelector('img.nicon[data-id="' + CSS.escape(ab[k]) + '"]');
          if (ik) ik.classList.add('focus');
          var rr = all[j].getBoundingClientRect();
          pts.push([rr.left + rr.width / 2, rr.top + rr.height / 2]);
        }
      }
    }
    var edges = document.querySelectorAll('g.edge');
    for (var m = 0; m < edges.length; m++) {
      var et = edges[m].querySelector('title'), path = edges[m].querySelector('path');
      if (et && et.textContent.trim() === ab[0] + '->' + ab[1] && path) {
        edges[m].classList.add('focus');
        try {             // start/end of the real arrow, in screen pixels
          var L = path.getTotalLength(), M = path.getScreenCTM();
          var p0 = path.getPointAtLength(0).matrixTransform(M), p1 = path.getPointAtLength(L).matrixTransform(M);
          pts = [[p0.x, p0.y], [p1.x, p1.y]];
        } catch (e) {}
      }
    }
    document.body.classList.add('dim');
    if (pts.length === 2)
      document.body.setAttribute('data-flow', [pts[0][0], pts[0][1], pts[1][0], pts[1][1]].map(Math.round).join(','));
    return;
  }
  if (!el) return;
  document.body.classList.add('dim');
  el.classList.add('focus');
  var r = el.getBoundingClientRect(), cur = document.getElementById('cursor');
  cur.style.left = Math.min(r.right - 8, %d) + 'px';
  cur.style.top = Math.min(r.top + r.height * 0.55, %d) + 'px';
  if (FOCUS !== 'shot') cur.style.display = 'block';   // screenshots have their own red boxes
  if (ZOOM) {
    // scale to the size of the focused part, then move it to the centre without
    // showing empty space beyond the slide edges
    var W = %d, H = %d;
    var s = Math.max(1.2, Math.min(SCALE, (W * 0.75) / r.width, (H * 0.6) / r.height));
    var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    var dx = W / 2 - cx, dy = H / 2 - cy;
    dx = Math.min(dx, s * cx - cx); dx = Math.max(dx, W - cx - s * (W - cx));
    dy = Math.min(dy, s * cy - cy); dy = Math.max(dy, H - cy - s * (H - cy));
    var st = document.getElementById('stage');
    st.style.transformOrigin = cx + 'px ' + cy + 'px';
    st.style.transform = 'translate(' + dx + 'px,' + dy + 'px) scale(' + s + ')';
  }
})();
</script>"""


def _page(body, focus="none", zoom=False, extra="", icons=None):
    js = FOCUS_JS % (json.dumps(focus), "true" if zoom else "false", ZOOM, W - 70, H - 70, W, H)
    icon_js = ICON_JS % json.dumps(icons) if icons else ""
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head>"
            f"<body><div id='stage'>{body}{extra}{CURSOR}</div>{icon_js}{js}</body></html>")


def _icon_uri(key, workdir):
    """Official Azure icon (SVG) for a node, from the downloaded icon zip. None if unavailable."""
    name = ICONS.get(key)
    if not name or not ICONS_ZIP.exists():
        return None
    out = workdir / "icons" / f"{key}.svg"
    if not out.exists():
        try:
            with zipfile.ZipFile(ICONS_ZIP) as z:
                match = [n for n in z.namelist() if n.endswith(f"-icon-service-{name}.svg")]
                if not match:
                    return None
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(z.read(sorted(match)[0]))
        except Exception as e:
            print(f"Icon '{key}' skipped: {e}")
            return None
    return out.resolve().as_uri()


def _chrome():
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("Chrome / Chromium not found")


def _shot(html_text, html_path, png_path, w=W, h=H):
    html_path.write_text(html_text, encoding="utf-8")
    run([_chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=1", "--virtual-time-budget=3000", f"--window-size={w},{h}",
         f"--screenshot={png_path}", html_path.resolve().as_uri()])
    for _ in range(50):                     # some browsers write the file slightly later
        if png_path.exists() and png_path.stat().st_size > 0:
            return
        time.sleep(0.2)
    raise RuntimeError(f"Screenshot not created: {png_path}")


def _flow_coords(html_text, html_path):
    """Packet start/end (x1,y1,x2,y2 in slide pixels) for a flow:A>B step, read from the page."""
    html_path.write_text(html_text, encoding="utf-8")
    try:
        dom = run([_chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                   "--force-device-scale-factor=1", "--virtual-time-budget=3000", f"--window-size={W},{H}",
                   "--dump-dom", html_path.resolve().as_uri()])
    except Exception as e:
        print(f"Flow position failed ({str(e)[-200:]}); showing the arrow without a moving packet")
        return None
    m = re.search(r'data-flow="(-?\d+),(-?\d+),(-?\d+),(-?\d+)"', dom)
    if not m:
        return None
    c = [int(v) for v in m.groups()]
    if not all(0 <= c[i] <= (W if i % 2 == 0 else H) for i in range(4)) or (c[0], c[1]) == (c[2], c[3]):
        return None
    return c


def _terminal_body(seg, unit, upto, partial=None, cursor=True):
    """Terminal window: commands before `upto` complete; command `upto` typed up to `partial`
    characters (None = complete, with its output)."""
    cmds, lines = seg["commands"], []
    first = max(0, upto - 1)                         # show at most the previous + current command
    for k in range(first, min(upto + 1, len(cmds))):
        c = cmds[k]
        typing = k == upto and partial is not None
        text = c["cmd"][:partial] if typing else c["cmd"]
        cur = "<span class='cur'>_</span>" if typing and cursor else ""
        lines.append(f"<div><span class='pr'>azureuser@cloudshell:~$ </span>{html.escape(text)}{cur}</div>")
        if not typing:
            lines += [f"<div class='out'>{html.escape(o)}</div>" for o in c["output"]]
    if partial is None and upto >= len(cmds) - 1:
        lines.append("<div><span class='pr'>azureuser@cloudshell:~$ </span><span class='cur'>_</span></div>")
    return (f"<div class='top'><div class='brand'>Azure <span>Tamizha</span></div>"
            f"<div>Lesson {unit['global_lesson_no']} · Part {unit['part_no']}</div></div>"
            f"<div class='badge' style='background:{TYPE_COLOR['terminal']}'>{TYPE_LABEL['terminal']}</div><br>"
            f"<h1>{html.escape(seg['slide_heading'])}</h1>"
            f"<div class='term'><div class='tbar'><span></span><span></span><span></span>"
            f"<b>Azure Cloud Shell (Bash)</b></div><div class='tbody'>{''.join(lines)}</div></div>")


def _terminal_frames(i, seg, unit, workdir):
    """Per step: first time a command is focused -> typing animation frames; otherwise a still."""
    frames, typed, shown = [], set(), -1
    for j, step in enumerate(seg["steps"]):
        f = step["focus"]
        if f.startswith("cmd:") and int(f[4:]) - 1 not in typed:
            n = int(f[4:]) - 1
            cmd = seg["commands"][n]["cmd"]
            cuts = sorted({max(1, round(len(cmd) * k / 6)) for k in range(1, 7)})
            stages = []
            for k, cut in enumerate([0] + cuts):
                png = workdir / f"s{i:03d}_t{n}_{k}.png"
                _shot(_page(_terminal_body(seg, unit, n, cut)), workdir / f"s{i:03d}_t{n}_{k}.html", png)
                stages.append(png)
            final = workdir / f"s{i:03d}_t{n}_done.png"
            _shot(_page(_terminal_body(seg, unit, n)), workdir / f"s{i:03d}_t{n}_done.html", final)
            frames.append({"kind": "type", "stages": stages, "final": final, "chars": len(cmd)})
            typed.add(n)
            shown = max(shown, n)
        else:
            n = int(f[4:]) - 1 if f.startswith("cmd:") else shown
            png = workdir / f"s{i:03d}_still{j}.png"
            body = _terminal_body(seg, unit, max(n, 0), None if n >= 0 else 0, cursor=n >= 0)
            _shot(_page(body), workdir / f"s{i:03d}_still{j}.html", png)
            frames.append((png, None))
    return frames


def _portal_body(seg, unit, shot):
    """Portal steps on the left, the real Microsoft Learn screenshot on the right, with credit."""
    points = "".join(f"<li>{html.escape(p)}</li>" for p in seg["slide_points"])
    uri = pathlib.Path(shot).resolve().as_uri()
    return (f"<div class='top'><div class='brand'>Azure <span>Tamizha</span></div>"
            f"<div>Lesson {unit['global_lesson_no']} · Part {unit['part_no']}</div></div>"
            f"<div class='badge' style='background:{TYPE_COLOR['portal_steps']}'>{TYPE_LABEL['portal_steps']}</div><br>"
            f"<h1>{html.escape(seg['slide_heading'])}</h1>"
            f"<div class='pcols'><ul>{points}</ul><div class='shotbox'><img class='shot' src='{uri}'>"
            f"<div class='credit'>{html.escape(seg.get('shot_credit', ''))}</div></div></div>"
            f"<div class='foot'>{html.escape(unit['lesson']['title_en'])}</div>")


def _portal_frames(i, seg, unit, workdir):
    """Per step: the slide with the current point highlighted, then a zoom onto the screenshot."""
    cache, frames = {}, []
    first = next(st["shot"] for st in seg["steps"] if st.get("shot"))
    for step in seg["steps"]:
        shot = step.get("shot") or first
        f = step["focus"] if step["focus"] == "heading" or step["focus"].startswith("point:") else "none"
        key = (f, shot)
        if key not in cache:
            k, body = len(cache), _portal_body(seg, unit, shot)
            full, zoom = workdir / f"s{i:03d}_pshot{k}_full.png", workdir / f"s{i:03d}_pshot{k}_zoom.png"
            _shot(_page(body, f), workdir / f"s{i:03d}_pshot{k}_full.html", full)
            _shot(_page(body, "shot", True), workdir / f"s{i:03d}_pshot{k}_zoom.html", zoom)
            cache[key] = (full, zoom)
        frames.append(cache[key])
    return frames, 2 * len(cache)


def _diagram_svg(diagram, workdir, name):
    nodes, edges = diagram.get("nodes", []), diagram.get("edges", [])
    if len(nodes) < 2:
        return ""

    def q(s):
        return '"' + str(s).replace('"', "'") + '"'

    lines = ['digraph G {', 'rankdir=LR; bgcolor="transparent"; pad=0.3; nodesep=0.6; ranksep=1.0;',
             'node [shape=box style="rounded,filled" fillcolor="#E6F2FB" color="#0078D4" penwidth=2.5 '
             'fontname="Noto Sans" fontsize=22 margin="0.3,0.2"];',
             'edge [color="#44546A" penwidth=2 fontname="Noto Sans" fontsize=18 arrowsize=1.2];']
    for n in nodes:
        extra = ' height=1.6 labelloc=b' if n.get("icon_uri") else ""
        lines.append(f'{q(n.get("id"))} [label={q(n.get("label", n.get("id")))}{extra}];')
    for e in edges:
        if isinstance(e, (list, tuple)) and len(e) >= 2:
            label = f' [label={q(e[2])}]' if len(e) > 2 and e[2] else ""
            lines.append(f"{q(e[0])} -> {q(e[1])}{label};")
    lines.append("}")
    dot, svg = workdir / f"{name}.dot", workdir / f"{name}.svg"
    dot.write_text("\n".join(lines), encoding="utf-8")
    try:
        run(["dot", "-Tsvg", str(dot), "-o", str(svg)])
    except Exception as e:
        print(f"Diagram failed ({e}); slide will show points only")
        return ""
    return re.sub(r"^.*?(<svg)", r"\1", svg.read_text(encoding="utf-8"), flags=re.S)


def _content_body(i, seg, unit, workdir):
    """Returns (html_body, icons) where icons = {node_id: icon file URI}."""
    kind = seg.get("type", "concept")
    color = TYPE_COLOR.get(kind, "#0078D4")
    points = "".join(f"<li>{html.escape(p)}</li>" for p in seg["slide_points"])
    icons = {}
    for n in seg["diagram"]["nodes"]:
        uri = _icon_uri(n.get("icon"), workdir) if n.get("icon") else None
        n["icon_uri"] = uri
        if uri:
            icons[str(n.get("id"))] = uri
    svg = _diagram_svg(seg["diagram"], workdir, f"diagram_{i:03d}") if seg["diagram"]["nodes"] else ""
    if not svg:
        icons = {}
    ul = "<ul class='quiz'>" if kind == "quiz" else "<ul>"
    if svg and points:
        main = f"<div class='cols'>{ul}{points}</ul><div class='diagram'>{svg}</div></div>"
    elif svg:
        main = f"<div class='diagram'>{svg}</div>"
    else:
        main = f"{ul}{points}</ul>"
    return (f"<div class='top'><div class='brand'>Azure <span>Tamizha</span></div>"
            f"<div>Lesson {unit['global_lesson_no']} · Part {unit['part_no']}</div></div>"
            f"<div class='badge' style='background:{color}'>{TYPE_LABEL.get(kind, 'Concept')}</div><br>"
            f"<h1>{html.escape(seg['slide_heading'])}</h1>{main}"
            f"<div class='foot'>{html.escape(unit['lesson']['title_en'])}</div>"), icons


def title_slide(unit, workdir):
    l = unit["lesson"]
    body = (f"<div class='title'><div class='k'>{CHANNEL_NAME} · Lesson {unit['global_lesson_no']}"
            f" · Part {unit['part_no']}/{unit['total_parts']}</div>"
            f"<div class='t'>{html.escape(l['title_ta'])}</div>"
            f"<div class='s'>{html.escape(l['title_en'])}</div></div>")
    png = workdir / "slide_title.png"
    _shot(_page(body), workdir / "slide_title.html", png)
    return png


THUMB_CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
html, body { width:1280px; height:720px; overflow:hidden; }
body { font-family:'Noto Sans Tamil','Noto Sans',sans-serif; color:#fff;
       background:radial-gradient(circle at 78% 40%, #1E90FF 0%, #0078D4 30%, #0B2A4A 75%); }
.badge { position:absolute; top:40px; left:48px; background:#FFD400; color:#0B2A4A; font-weight:900;
         font-size:64px; padding:6px 30px; border-radius:18px; transform:rotate(-3deg);
         box-shadow:0 8px 0 rgba(0,0,0,.35); }
.part { position:absolute; top:58px; left:420px; font-size:40px; font-weight:800; color:#FFD400; }
.text { position:absolute; left:48px; top:190px; width:760px; font-size:112px; font-weight:900;
        line-height:1.12; text-shadow:0 6px 0 #062038, 0 0 30px rgba(0,0,0,.5); }
.text span { color:#FFD400; }
.cloud { position:absolute; right:40px; top:150px; width:420px; opacity:.95;
         filter:drop-shadow(0 12px 20px rgba(0,0,0,.4)); }
.strip { position:absolute; bottom:0; left:0; width:100%; height:96px; background:#FFD400; color:#0B2A4A;
         display:flex; align-items:center; padding:0 48px; font-size:46px; font-weight:900; }
.strip b { color:#0078D4; margin-left:16px; }
"""

CLOUD_SVG = ("<svg class='cloud' viewBox='0 0 64 44'><path d='M50 18a12 12 0 0 0-23-4A9 9 0 0 0 14 22a8 8 0 0 0 "
             "1 16h34a10 10 0 0 0 1-20z' fill='#E6F2FB' stroke='#50E6FF' stroke-width='1.5'/>"
             "<text x='32' y='33' font-size='11' font-weight='900' text-anchor='middle' fill='#0078D4' "
             "font-family='Noto Sans'>AZURE</text></svg>")


THEMES_FILE = pathlib.Path(__file__).resolve().parent.parent / "data" / "thumb_themes.json"

THUMB2_CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
html, body { width:1280px; height:720px; overflow:hidden; }
body { font-family:'Noto Sans Tamil','Noto Sans','Nirmala UI',sans-serif; color:#fff; background:PANEL; position:relative; }
.left { position:absolute; left:0; top:0; width:770px; height:720px;
        background:linear-gradient(160deg, LFROM 0%, LTO 100%); clip-path:polygon(0 0,100% 0,88% 100%,0 100%); }
.tag { position:absolute; top:44px; left:52px; background:PANEL; color:HI; font-weight:900; font-size:40px;
       letter-spacing:4px; padding:8px 24px; border-radius:12px; font-family:'Noto Sans','Segoe UI',sans-serif; }
.text { position:absolute; left:52px; top:140px; width:640px; height:400px; font-size:128px; font-weight:900;
        line-height:1.08; text-shadow:0 6px 0 rgba(0,0,0,.35); overflow:hidden; overflow-wrap:break-word; }
.text span { display:inline-block; color:HITEXT; background:HI; padding:0 18px; margin-top:14px; border-radius:14px;
             font-size:.78em; text-shadow:none; }
.sub { position:absolute; left:52px; bottom:52px; width:620px; font-size:40px; font-weight:800; color:SUB;
       white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.pic { position:absolute; right:14px; top:135px; width:510px; }
.corner { position:absolute; right:36px; bottom:36px; font-size:30px; font-weight:800; color:#9AA4AE;
          font-family:'Noto Sans','Segoe UI',sans-serif; }
.corner b { color:HI; }
"""

# shrink the big words until they fit their box (long Tamil text must never overflow)
THUMB2_FIT = ("<script>const t=document.querySelector('.text');let s=128;"
              "while((t.scrollHeight>t.clientHeight||t.scrollWidth>t.clientWidth)&&s>44){s-=4;t.style.fontSize=s+'px';}"
              "</script>")


def _thumb_theme(unit):
    name = unit["lesson"].get("thumb_theme")
    if not name:
        return None
    try:
        theme = json.loads(THEMES_FILE.read_text(encoding="utf-8")).get("themes", {}).get(name)
    except (OSError, ValueError) as e:
        print(f"Thumbnail themes not loaded ({e}); using the original design")
        return None
    if not theme:
        print(f"Thumbnail theme '{name}' not found; using the original design")
    return theme


def _thumbnail_v2(unit, data, workdir, th):
    """Design A+B: topic colour on the left with big topic words, topic picture on the right, small class number."""
    words = data.get("thumb_text") or unit["lesson"]["title_ta"]
    parts = words.split()
    if len(parts) > 1:                       # last word on a highlight block; a word never breaks at its hyphen
        words_html = (" ".join(f"<i style='font-style:normal;white-space:nowrap'>{html.escape(w)}</i>" for w in parts[:-1])
                      + "<br><span>" + html.escape(parts[-1]) + "</span>")
    else:
        words_html = "<span>" + html.escape(words) + "</span>"
    part = f" · <b>Part {unit['part_no']}</b>" if unit["total_parts"] > 1 else ""
    sub = data.get("thumb_sub") or ""
    svg = th["svg"]
    for key in ("main", "hi", "dark"):
        svg = svg.replace("{" + key + "}", th["panel"] if key == "dark" else th[key])
    css = THUMB2_CSS
    for k, v in (("PANEL", th["panel"]), ("LFROM", th["left_from"]), ("LTO", th["left_to"]),
                 ("HITEXT", th["hi_text"]), ("HI", th["hi"]), ("SUB", th["sub"])):
        css = css.replace(k, v)
    body = (f"<div class='left'></div><div class='tag'>{html.escape(th['tag'])}</div>"
            f"<div class='text'>{words_html}</div>"
            + (f"<div class='sub'>{html.escape(sub)}</div>" if sub else "")
            + svg
            + f"<div class='corner'>Class {unit['global_lesson_no']}{part} · {html.escape(CHANNEL_NAME)}</div>")
    page = (f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head>"
            f"<body>{body}{THUMB2_FIT}</body></html>")
    png = workdir / "thumbnail.png"
    _shot(page, workdir / "thumbnail.html", png, 1280, 720)
    return png


def thumbnail(unit, data, workdir):
    """1280x720 click-worthy thumbnail: class number, 2-4 huge words, bright colours.
    Lessons with a "thumb_theme" in the syllabus use the newer A+B design instead."""
    th = _thumb_theme(unit)
    if th:
        return _thumbnail_v2(unit, data, workdir, th)
    words = data.get("thumb_text") or unit["lesson"]["title_ta"]
    parts = words.split()
    if len(parts) > 1:                       # last word highlighted in yellow
        words_html = html.escape(" ".join(parts[:-1])) + " <span>" + html.escape(parts[-1]) + "</span>"
    else:
        words_html = "<span>" + html.escape(words) + "</span>"
    part = f"<div class='part'>PART {unit['part_no']}</div>" if unit["total_parts"] > 1 else ""
    body = (f"<div class='badge'>CLASS {unit['global_lesson_no']}</div>{part}"
            f"<div class='text'>{words_html}</div>{CLOUD_SVG}"
            f"<div class='strip'>Azure in தமிழ் <b>· Beginners</b></div>")
    page = f"<!doctype html><html><head><meta charset='utf-8'><style>{THUMB_CSS}</style></head><body>{body}</body></html>"
    png = workdir / "thumbnail.png"
    _shot(page, workdir / "thumbnail.html", png, 1280, 720)
    return png


def end_slide(data, workdir):
    body = (f"<div class='title'><div class='k'>உங்க பதிலை Comment-ல சொல்லுங்க 👇</div>"
            f"<div class='t' style='font-size:64px'>{html.escape(data.get('student_question', ''))}</div>"
            f"<div class='s'>Subscribe · {CHANNEL_NAME}</div></div>")
    png = workdir / "slide_end.png"
    _shot(_page(body), workdir / "slide_end.html", png)
    return png


def build_slides(unit, data, workdir):
    """Returns (title_png, frames, end_png). frames[seg][step] = (full_png, zoom_png or None)."""
    workdir.mkdir(parents=True, exist_ok=True)
    title = title_slide(unit, workdir)
    frames, count = [], 0
    for i, seg in enumerate(data["segments"], 1):
        if seg.get("type") == "terminal" and seg.get("commands"):
            seg_frames = _terminal_frames(i, seg, unit, workdir)
            count += len(seg_frames)
            frames.append(seg_frames)
            continue
        if seg.get("type") == "portal_steps" and any(st.get("shot") for st in seg["steps"]):
            try:                                     # Phase 3: real portal screenshots
                seg_frames, n = _portal_frames(i, seg, unit, workdir)
                count += n
                frames.append(seg_frames)
                continue
            except Exception as e:
                print(f"Screenshot slide {i} failed ({str(e)[-200:]}); using the text slide")
        body, icons = _content_body(i, seg, unit, workdir)
        cache, seg_frames = {}, []
        for step in seg["steps"]:
            f = step["focus"]
            if f not in cache:
                safe = re.sub(r"[^A-Za-z0-9]+", "_", f)[:30]
                full = workdir / f"s{i:03d}_{safe}_full.png"
                zoom = None
                if f.startswith("flow:"):               # moving data packet along the arrow
                    page = _page(body, f, False, "", icons)
                    _shot(page, workdir / f"s{i:03d}_{safe}_full.html", full)
                    coords = _flow_coords(page, workdir / f"s{i:03d}_{safe}_dom.html")
                    cache[f] = {"kind": "flow", "png": full, "coords": coords} if coords else (full, None)
                    count += 1
                    seg_frames.append(cache[f])
                    continue
                if f.startswith("countdown:"):          # quiz thinking time: big number, no zoom
                    extra = (f"<div class='cd'><div class='cdn'>{int(f.split(':')[1])}</div>"
                             f"<div class='cdt'>Pause பண்ணி யோசிங்க ⏸</div></div>")
                    _shot(_page(body, "none", False, extra, icons), workdir / f"s{i:03d}_{safe}_full.html", full)
                else:
                    _shot(_page(body, f, False, "", icons), workdir / f"s{i:03d}_{safe}_full.html", full)
                    if f != "none":
                        zoom = workdir / f"s{i:03d}_{safe}_zoom.png"
                        _shot(_page(body, f, True, "", icons), workdir / f"s{i:03d}_{safe}_zoom.html", zoom)
                cache[f] = (full, zoom)
                count += 2 if zoom else 1
            seg_frames.append(cache[f])
        frames.append(seg_frames)
    end = end_slide(data, workdir)
    print(f"Slide images ready: {count + 2}")
    return title, frames, end


# ---------- Subscribe outro: a cute child + pulsing Subscribe button + ringing bell ----------
KID_X, KID_Y, KID_SIZE = 170, 300, 560          # where the child (round photo) sits on the outro
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}

OUTRO_CSS = f"""
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:{W}px; height:{H}px; overflow:hidden; }}
body {{ font-family:'Noto Sans Tamil','Noto Sans',sans-serif; color:#fff;
       background:linear-gradient(135deg,#0B2A4A 0%,#0063B1 60%,#0078D4 100%); }}
.glow {{ position:absolute; left:{KID_X - 60}px; top:{KID_Y - 60}px; width:{KID_SIZE + 120}px;
         height:{KID_SIZE + 120}px; border-radius:50%;
         background:radial-gradient(circle, rgba(80,230,255,.45) 0%, rgba(80,230,255,0) 70%); }}
.kidbg {{ position:absolute; left:{KID_X}px; top:{KID_Y}px; width:{KID_SIZE}px; height:{KID_SIZE}px;
          border-radius:50%; border:20px solid #fff; object-fit:cover; }}
.q {{ position:absolute; left:120px; right:120px; top:60px; padding:22px 34px; border-radius:24px;
      background:rgba(255,255,255,.13); font-size:38px; line-height:1.35; }}
.q b {{ color:#FFD400; }}
.right {{ position:absolute; left:830px; top:330px; width:1000px; }}
.say {{ font-size:76px; font-weight:800; color:#FFD400; line-height:1.2; text-shadow:0 5px 0 #062038; }}
.row {{ display:flex; align-items:center; gap:46px; margin-top:46px; }}
.sub {{ background:#FF0000; color:#fff; font-size:70px; font-weight:800; padding:18px 54px;
        border-radius:22px; box-shadow:0 8px 0 #A00000; transition:none; }}
.bell {{ font-size:120px; line-height:1; display:inline-block; transform-origin:50% 10%; }}
body.alt .sub {{ transform:scale(1.08); box-shadow:0 0 60px #FF6B6B, 0 8px 0 #A00000; }}
body.alt .bell {{ transform:rotate(-18deg); }}
.next {{ margin-top:50px; font-size:42px; opacity:.95; }}
.next b {{ color:#50E6FF; }}
.foot {{ position:absolute; bottom:0; left:0; width:100%; height:80px; background:#FFD400;
         color:#0B2A4A; display:flex; align-items:center; padding:0 60px; font-size:36px; font-weight:800; }}
"""


def _next_text(unit):
    if unit.get("next_subtopics"):
        return f"அடுத்த class ▶ <b>Part {unit['part_no'] + 1}</b>"
    if unit.get("next_lesson"):
        return f"அடுத்த class ▶ <b>{html.escape(unit['next_lesson']['title_en'])}</b>"
    return "<b>Course complete!</b> 🎉"


def _outro_page(unit, data, alt, kid_uri=None):
    kid = f"<img class='kidbg' src='{kid_uri}'>" if kid_uri else ""
    q = html.escape(data.get("student_question", ""))
    body = (f"<div class='glow'></div>{kid}"
            + (f"<div class='q'>💬 <b>Comment-ல சொல்லுங்க:</b> {q}</div>" if q else "")
            + "<div class='right'><div class='say'>மறக்காம Subscribe பண்ணுங்க!</div>"
              "<div class='row'><div class='sub'>▶ SUBSCRIBE</div><div class='bell'>🔔</div></div>"
              f"<div class='next'>{_next_text(unit)}</div></div>"
              f"<div class='foot'>{CHANNEL_NAME} · Azure in தமிழ்</div>")
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{OUTRO_CSS}</style></head>"
            f"<body class='{'alt' if alt else ''}'>{body}</body></html>")


def _kid_source(index, workdir):
    """A different child every video (in turn). Placeholder emoji child if no images were added."""
    kids = sorted(p for p in KIDS_DIR.glob("*") if p.suffix.lower() in IMG_EXT) if KIDS_DIR.exists() else []
    if kids:
        kid = kids[index % len(kids)]
        print(f"Outro child: {kid.name} ({index % len(kids) + 1} of {len(kids)})")
        return kid
    print("Outro child: placeholder (add images to assets/kids/)")
    png = workdir / "kid_placeholder.png"
    page = ("<!doctype html><html><head><meta charset='utf-8'><style>*{margin:0}html,body{width:560px;"
            "height:560px;overflow:hidden;background:radial-gradient(circle,#E6F2FB,#9CD2FF);display:flex;"
            "align-items:center;justify-content:center;font-size:380px;line-height:1}</style></head>"
            "<body>🧒</body></html>")
    _shot(page, workdir / "kid_placeholder.html", png, 560, 560)
    return png


def _kid_round(src, out):
    """Square-crop the child picture, white ring, transparent outside the circle."""
    inner, r = KID_SIZE - 40, KID_SIZE // 2
    run(["ffmpeg", "-y", "-i", str(src), "-vf",
         f"scale={inner}:{inner}:force_original_aspect_ratio=increase,crop={inner}:{inner},"
         f"pad={KID_SIZE}:{KID_SIZE}:20:20:white,format=rgba,"
         f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(lte(hypot(X-{r},Y-{r}),{r}),255,0)'",
         "-frames:v", "1", str(out)])
    if not out.exists() or out.stat().st_size == 0:
        raise RuntimeError("round child image not created")
    return out


def outro_slides(unit, data, workdir, index):
    """Returns (bg_png, bg_alt_png, kid_png or None). If kid_png is None the child is drawn
    into the backgrounds (no float animation, but nothing breaks)."""
    workdir.mkdir(parents=True, exist_ok=True)
    src = _kid_source(index, workdir)
    kid = None
    try:
        kid = _kid_round(src, workdir / "kid_round.png")
    except Exception as e:
        print(f"Child cut-out failed ({str(e)[-200:]}); drawing the child on the slide instead")
    kid_uri = None if kid else src.resolve().as_uri()
    bg, bg_alt = workdir / "outro_a.png", workdir / "outro_b.png"
    _shot(_outro_page(unit, data, False, kid_uri), workdir / "outro_a.html", bg)
    _shot(_outro_page(unit, data, True, kid_uri), workdir / "outro_b.html", bg_alt)
    return bg, bg_alt, kid
