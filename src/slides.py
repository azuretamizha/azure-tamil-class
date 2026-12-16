"""Render 1920x1080 slides as HTML -> PNG with headless Chrome (correct Tamil shaping).
For every spoken step two images are made: the slide with the focused part highlighted
(plus a pointer), and the same slide zoomed in on that part. Diagrams use Graphviz."""
import html
import json
import re
import shutil
import time

from config import CHANNEL_NAME
from utils import run

W, H = 1920, 1080
ZOOM = 1.8          # maximum zoom; small parts get more zoom, wide parts less
TYPE_LABEL = {"concept": "Concept", "analogy": "Real-life Example", "architecture": "Architecture",
              "scenario": "Real-time Scenario", "portal_steps": "Azure Portal Steps",
              "interview": "Interview Question", "practice": "Practice Task"}
TYPE_COLOR = {"concept": "#0078D4", "analogy": "#107C10", "architecture": "#5C2D91",
              "scenario": "#D83B01", "portal_steps": "#008575", "interview": "#A4262C",
              "practice": "#986F0B"}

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
body.dim g.node:not(.focus), body.dim g.edge {{ opacity:.28; }}
li.focus, h1.focus {{ background:#FFF4CE; outline:5px solid #FFB900; }}
g.node.focus path, g.node.focus polygon, g.node.focus ellipse {{ stroke:#FFB900; stroke-width:7px; fill:#FFF4CE; }}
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

FOCUS_JS = """<script>
(function(){
  var FOCUS = %s, ZOOM = %s, SCALE = %s;
  var el = null;
  if (FOCUS === 'heading') el = document.querySelector('h1');
  else if (FOCUS.indexOf('point:') === 0) el = document.querySelectorAll('li')[parseInt(FOCUS.slice(6)) - 1];
  else if (FOCUS.indexOf('node:') === 0) {
    var id = FOCUS.slice(5), nodes = document.querySelectorAll('g.node');
    for (var i = 0; i < nodes.length; i++) {
      var t = nodes[i].querySelector('title');
      if (t && t.textContent.trim() === id) { el = nodes[i]; break; }
    }
  }
  if (!el) return;
  document.body.classList.add('dim');
  el.classList.add('focus');
  var r = el.getBoundingClientRect(), cur = document.getElementById('cursor');
  cur.style.left = Math.min(r.right - 8, %d) + 'px';
  cur.style.top = Math.min(r.top + r.height * 0.55, %d) + 'px';
  cur.style.display = 'block';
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


def _page(body, focus="none", zoom=False):
    js = FOCUS_JS % (json.dumps(focus), "true" if zoom else "false", ZOOM, W - 70, H - 70, W, H)
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head>"
            f"<body><div id='stage'>{body}{CURSOR}</div>{js}</body></html>")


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
        lines.append(f'{q(n.get("id"))} [label={q(n.get("label", n.get("id")))}];')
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
    kind = seg.get("type", "concept")
    color = TYPE_COLOR.get(kind, "#0078D4")
    points = "".join(f"<li>{html.escape(p)}</li>" for p in seg["slide_points"])
    svg = _diagram_svg(seg["diagram"], workdir, f"diagram_{i:03d}") if seg["diagram"]["nodes"] else ""
    if svg and points:
        main = f"<div class='cols'><ul>{points}</ul><div class='diagram'>{svg}</div></div>"
    elif svg:
        main = f"<div class='diagram'>{svg}</div>"
    else:
        main = f"<ul>{points}</ul>"
    return (f"<div class='top'><div class='brand'>Azure <span>Tamizha</span></div>"
            f"<div>Lesson {unit['global_lesson_no']} · Part {unit['part_no']}</div></div>"
            f"<div class='badge' style='background:{color}'>{TYPE_LABEL.get(kind, 'Concept')}</div><br>"
            f"<h1>{html.escape(seg['slide_heading'])}</h1>{main}"
            f"<div class='foot'>{html.escape(unit['lesson']['title_en'])}</div>")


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


def thumbnail(unit, data, workdir):
    """1280x720 click-worthy thumbnail: class number, 2-4 huge words, bright colours."""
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
        body = _content_body(i, seg, unit, workdir)
        cache, seg_frames = {}, []
        for step in seg["steps"]:
            f = step["focus"]
            if f not in cache:
                safe = re.sub(r"[^A-Za-z0-9]+", "_", f)[:30]
                full = workdir / f"s{i:03d}_{safe}_full.png"
                _shot(_page(body, f, False), workdir / f"s{i:03d}_{safe}_full.html", full)
                zoom = None
                if f != "none":
                    zoom = workdir / f"s{i:03d}_{safe}_zoom.png"
                    _shot(_page(body, f, True), workdir / f"s{i:03d}_{safe}_zoom.html", zoom)
                cache[f] = (full, zoom)
                count += 2 if zoom else 1
            seg_frames.append(cache[f])
        frames.append(seg_frames)
    end = end_slide(data, workdir)
    print(f"Slide images ready: {count + 2}")
    return title, frames, end
