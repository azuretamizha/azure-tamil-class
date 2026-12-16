"""Render 1920x1080 slides as HTML -> PNG with headless Chrome (correct Tamil shaping).
Architecture diagrams are drawn with Graphviz."""
import html
import re
import shutil

from config import CHANNEL_NAME
from utils import run

W, H = 1920, 1080
TYPE_LABEL = {"concept": "Concept", "analogy": "Real-life Example", "architecture": "Architecture",
              "scenario": "Real-time Scenario", "portal_steps": "Azure Portal Steps",
              "interview": "Interview Question"}
TYPE_COLOR = {"concept": "#0078D4", "analogy": "#107C10", "architecture": "#5C2D91",
              "scenario": "#D83B01", "portal_steps": "#008575", "interview": "#A4262C"}

CSS = f"""
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ width:{W}px; height:{H}px; overflow:hidden; background:#F5F8FC; color:#1B1B1B;
       font-family:'Noto Sans Tamil','Noto Sans',sans-serif; }}
.top {{ height:90px; background:#0B2A4A; color:#fff; display:flex; align-items:center;
        justify-content:space-between; padding:0 60px; font-size:30px; }}
.brand {{ font-weight:700; letter-spacing:1px; }} .brand span {{ color:#50E6FF; }}
.badge {{ display:inline-block; color:#fff; font-size:28px; font-weight:700; padding:8px 22px;
          border-radius:30px; margin:50px 0 0 80px; }}
h1 {{ font-size:66px; margin:24px 80px 0 80px; line-height:1.2; color:#0B2A4A; }}
ul {{ margin:40px 80px 0 120px; font-size:46px; line-height:1.45; }}
li {{ margin-bottom:18px; }}
.diagram {{ margin:30px 80px 0 80px; height:640px; display:flex; justify-content:center;
            align-items:center; background:#fff; border-radius:24px; border:2px solid #DDE6F0; }}
.diagram svg {{ max-width:1700px; max-height:600px; }}
.cols {{ display:flex; gap:40px; }} .cols ul {{ flex:1; font-size:40px; }}
.cols .diagram {{ flex:1.3; margin-left:0; height:600px; }}
.foot {{ position:absolute; bottom:0; width:100%; height:70px; background:#E8EEF6;
         display:flex; align-items:center; padding:0 60px; font-size:26px; color:#44546A; }}
.title {{ background:linear-gradient(135deg,#0B2A4A,#0078D4); color:#fff; height:{H}px;
          display:flex; flex-direction:column; justify-content:center; padding:0 120px; }}
.title .k {{ font-size:40px; color:#50E6FF; font-weight:700; }}
.title .t {{ font-size:84px; font-weight:700; margin:30px 0; line-height:1.25; }}
.title .s {{ font-size:46px; opacity:.9; }}
"""


def _page(body):
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"


def _chrome():
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        path = shutil.which(name)
        if path:
            return path
    raise RuntimeError("Chrome / Chromium not found")


def _shot(html_text, html_path, png_path):
    html_path.write_text(html_text, encoding="utf-8")
    run([_chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
         "--force-device-scale-factor=1", f"--window-size={W},{H}",
         f"--screenshot={png_path}", html_path.resolve().as_uri()])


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
        if len(e) >= 2:
            label = f' [label={q(e[2])}]' if len(e) > 2 and e[2] else ""
            lines.append(f"{q(e[0])} -> {q(e[1])}{label};")
    lines.append("}")
    dot = workdir / f"{name}.dot"
    svg = workdir / f"{name}.svg"
    dot.write_text("\n".join(lines), encoding="utf-8")
    try:
        run(["dot", "-Tsvg", str(dot), "-o", str(svg)])
    except Exception as e:
        print(f"Diagram failed ({e}); slide will show points only")
        return ""
    text = svg.read_text(encoding="utf-8")
    return re.sub(r"^.*?(<svg)", r"\1", text, flags=re.S)   # drop XML header


def title_slide(unit, data, workdir):
    l = unit["lesson"]
    body = (f"<div class='title'><div class='k'>{CHANNEL_NAME} · Lesson {unit['global_lesson_no']}"
            f" · Part {unit['part_no']}/{unit['total_parts']}</div>"
            f"<div class='t'>{html.escape(l['title_ta'])}</div>"
            f"<div class='s'>{html.escape(l['title_en'])}</div></div>")
    png = workdir / "slide_000.png"
    _shot(_page(body), workdir / "slide_000.html", png)
    return png


def end_slide(data, workdir):
    body = (f"<div class='title'><div class='k'>உங்க பதிலை Comment-ல சொல்லுங்க 👇</div>"
            f"<div class='t' style='font-size:64px'>{html.escape(data.get('student_question', ''))}</div>"
            f"<div class='s'>Subscribe · {CHANNEL_NAME}</div></div>")
    png = workdir / "slide_end.png"
    _shot(_page(body), workdir / "slide_end.html", png)
    return png


def content_slide(i, seg, unit, workdir):
    kind = seg.get("type", "concept")
    color = TYPE_COLOR.get(kind, "#0078D4")
    points = "".join(f"<li>{html.escape(str(p))}</li>" for p in seg["slide_points"])
    svg = _diagram_svg(seg["diagram"], workdir, f"diagram_{i:03d}") if kind == "architecture" else ""
    if svg and points:
        main = f"<div class='cols'><ul>{points}</ul><div class='diagram'>{svg}</div></div>"
    elif svg:
        main = f"<div class='diagram'>{svg}</div>"
    else:
        main = f"<ul>{points}</ul>"
    body = (f"<div class='top'><div class='brand'>Azure <span>Tamizha</span></div>"
            f"<div>Lesson {unit['global_lesson_no']} · Part {unit['part_no']}</div></div>"
            f"<div class='badge' style='background:{color}'>{TYPE_LABEL.get(kind, 'Concept')}</div>"
            f"<h1>{html.escape(seg['slide_heading'])}</h1>{main}"
            f"<div class='foot'>{html.escape(unit['lesson']['title_en'])}</div>")
    png = workdir / f"slide_{i:03d}.png"
    _shot(_page(body), workdir / f"slide_{i:03d}.html", png)
    return png


def build_slides(unit, data, workdir):
    workdir.mkdir(parents=True, exist_ok=True)
    title = title_slide(unit, data, workdir)
    content = [content_slide(i, s, unit, workdir) for i, s in enumerate(data["segments"], 1)]
    end = end_slide(data, workdir)
    print(f"Slides ready: {len(content) + 2}")
    return title, content, end
