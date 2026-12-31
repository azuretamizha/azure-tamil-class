"""Professor-style Tamil class script (Prompt 2) + fix step.
Each slide's narration is split into small 'steps'; each step says which part of the slide
to focus (zoom + highlight) while it is spoken."""
import json
import re
from pathlib import Path

from config import ICONS, MAX_WORDS, MIN_WORDS
from docs_shots import load_articles
from gemini import ask_json

ICON_KEYS = ", ".join(sorted(ICONS))
DOCS = load_articles()
DOCS_LIST = "\n".join(f'    "{k}" = {v["title"]}' for k, v in DOCS.items()) or '    (none available, use "")'

PROMPT = """You are a friendly, experienced Tamil college professor teaching Microsoft Azure
to absolute beginners in a classroom. Students may have no IT background. Channel: "Azure Tamizha".

COURSE: {course_title}
MODULE {module_no}: {module_title}
LESSON {lesson_no}: {lesson_title}
THIS VIDEO: Part {part_no} of {total_parts}
COVER ONLY THESE SUBTOPICS NOW: {subtopics}
PREVIOUS CLASS SUMMARY: {previous_summary}
AFTER THIS VIDEO: {after}
{practice}
SPEAKING STYLE (very important - it will be read aloud by a male Tamil voice):
- Natural SPOKEN Tamil (பேச்சுத் தமிழ்), exactly how a teacher talks in class, not book Tamil.
- Technical terms stay in English letters (Virtual Machine, Resource Group, Subscription...).
  NEVER write a technical term in Tamil letters - the voice reads Tamil letters literally and
  mispronounces them. Write "Cloud-ல" not "கிளவுட்ல", "Server" not "சர்வர்", "Network" not "நெட்வொர்க்".
- Short sentences. Use "..." for natural pauses.
- Talk TO the students: "நீங்க யோசிச்சு பாருங்க...", "சரியா?", "புரியுதா?", "இப்போ இதை பாருங்க..."
- Explain every new term with an everyday Tamil Nadu example
  (rented house vs own house, EB bill, bank locker, tea shop, bus pass, apartment...).
- Assume NOTHING that earlier lessons did not teach. One idea at a time:
  explain -> example -> why it matters in a real IT job.
- Never use Hindi, Malayalam, Telugu, Kannada or any other Indian script.
- No politics, religion, or jokes about people.

SEGMENTS - a list; each segment = one slide. Types:
- "concept": what it is, in simple words
- "analogy": an everyday Tamil Nadu example
- "architecture": a simple diagram (fill "diagram" with 3-8 nodes and edges, short labels)
- "scenario": a FICTIONAL company (e.g. a Chennai online textile shop): their problem and the solution
- "portal_steps": steps in the Azure portal, one step per slide point (only when it fits the lesson).
  Add "docs": the key of the official Microsoft Learn article that shows these exact portal steps
  (the video then shows its real screenshots), chosen ONLY from this list, or "" if none matches:
{docs_list}
- "interview": one common interview question and a short answer
- "practice": the practice task, as clear steps (ONLY if a practice task is given above)
- "terminal": ONLY when the lesson teaches commands (Linux basics, networking commands like
  ping / nslookup / curl, Azure CLI in Cloud Shell). Fill "commands" with 1-3 items:
  {{"cmd": "a REAL, correct, SAFE read-only bash command (Linux / Azure Cloud Shell bash)",
    "output": ["2-6 short lines of realistic example output; use placeholders like example.com,
                10.0.0.4, <your-name>; never real secrets"]}}. Never destructive commands
  (no rm -rf, no shutdown, no deleting resources). Steps use focus "cmd:N" while command N is
  typed and explained (the video types it letter by letter, then shows the output).
- "quiz": ONE quick multiple-choice question about THIS video. "slide_heading" = the question
  (short, Tamil + English terms), "slide_points" = exactly 3 short options, "answer" = 1, 2 or 3
  (the correct option). Steps: step 1 (focus "heading") reads the question and the 3 options and
  says "Pause பண்ணி யோசிங்க..."; step 2 explains the correct answer and why (the video shows a
  5-second countdown between them automatically).
Order: 1 opening segment ("concept"; if part > 1 start with "போன class-ல நாம ... பார்த்தோம்"),
then 6-10 teaching segments (include at least one "analogy", plus an "architecture" and a "scenario"
whenever the topic allows), then 1 "quiz", then the "practice" segment if given, then 1 recap
segment ("concept", 3 key points) that asks one question for the comments and says what comes
in the next class.

DIAGRAM ICONS: every diagram node may have "icon" = one of these official Azure icon keys
when the node IS that Azure service: {icon_keys}. Use "" for anything else
(laptop, people, a shop, "Internet"...). Never use an icon for a different service.

STEPS (this drives the camera zoom, so be precise):
- Each segment has 2-5 "steps". Each step = 1-3 spoken sentences ("say").
- "focus" = what the viewer should look at WHILE that step is spoken:
  "heading" | "point:N" (N = 1-based slide point) | "node:ID" (a diagram node id) |
  "flow:A>B" (data travelling along the arrow from node A to node B - a glowing packet moves) |
  "cmd:N" (terminal segments only) | "none".
- When you talk about a slide point, focus that point. When you explain a part of the
  diagram, focus that node, one node at a time, following the data flow. When you explain HOW
  data moves (request goes from user to server...), use "flow:A>B" for that arrow.

ACCURACY: only correct, current Azure information. No exact prices, free-tier amounts or limits;
say "roughly" or tell students to check the official page. Never invent features.

LENGTH: 800-1000 Tamil words in total across all steps (5-7 minutes spoken at a natural pace).

Return ONLY JSON:
{{
 "hook": "1-2 short spoken Tamil sentences (max 30 words) said in the FIRST seconds over the title screen: what students will be able to do after this video and why it matters. Start directly with energy, no greeting. e.g. 'இந்த video முடியும்போது, உங்க phone-ல RAM ஏன் முக்கியம்னு நீங்களே explain பண்ணுவீங்க...'",
 "title_topic": "short topic for the YouTube title, Tamil + English mix, max 40 characters, e.g. 'CPU, RAM, Storage எளிமையா'",
 "thumb_text": "2-4 big words for the thumbnail, Tamil or Tamil+English, curiosity style, e.g. 'RAM-னா என்ன?'",
 "thumb_sub": "2-3 short English keywords from this video for the thumbnail, separated by ' · ', max 40 characters, e.g. 'Commit · Branch · Pull Request'",
 "video_title": "Tamil + English title, max 90 characters, e.g. 'Azure Tamil Class 3 | CPU, RAM, Storage எளிமையா (Part 1)'",
 "description": "3-4 Tamil sentences: what students will learn",
 "tags": ["azure tamil", "azure in tamil", "... 8-12 tags"],
 "segments": [
   {{"type": "architecture",
     "slide_heading": "short English heading",
     "slide_points": ["max 4 short points"],
     "diagram": {{"nodes": [{{"id": "user", "label": "Users", "icon": "users"}}, {{"id": "web", "label": "Web Server", "icon": "vm"}}],
                 "edges": [["user", "web", "HTTPS"]]}},
     "steps": [{{"focus": "node:user", "say": "Tamil sentence"}}, {{"focus": "flow:user>web", "say": "request travels..."}}, {{"focus": "node:web", "say": "Tamil sentence"}}]}},
   {{"type": "terminal", "slide_heading": "DNS lookup பண்ணலாம்", "slide_points": [], "diagram": {{"nodes": [], "edges": []}},
     "commands": [{{"cmd": "nslookup example.com", "output": ["Server:  10.0.0.1", "Name:    example.com", "Address: 93.184.215.14"]}}],
     "steps": [{{"focus": "cmd:1", "say": "Tamil explanation while typing"}}, {{"focus": "none", "say": "output explained"}}]}},
   {{"type": "portal_steps", "slide_heading": "Resource Group create பண்ணலாம்", "docs": "resource_group_create",
     "slide_points": ["Search Resource groups", "Click Create", "Fill name + region", "Review + create"],
     "diagram": {{"nodes": [], "edges": []}},
     "steps": [{{"focus": "point:1", "say": "Tamil sentence"}}, {{"focus": "point:2", "say": "Tamil sentence"}}]}},
   {{"type": "quiz", "slide_heading": "Question?", "slide_points": ["option", "option", "option"], "answer": 2,
     "diagram": {{"nodes": [], "edges": []}},
     "steps": [{{"focus": "heading", "say": "question + options + Pause பண்ணி யோசிங்க..."}}, {{"focus": "point:2", "say": "correct answer + why"}}]}}
 ],
 "summary_for_next_class": "2-3 English sentences of what was taught",
 "student_question": "one Tamil question for the comments"
}}
For non-architecture segments set "diagram" to {{"nodes": [], "edges": []}}."""

FIX_PROMPT = """A reviewer found problems in this Tamil Azure class script:
ISSUES: {issues}

Current JSON:
{current}

Rewrite the JSON so every issue is fixed. Keep the same lesson, subtopics, style, structure,
steps/focus format and JSON format. Do not add new risky claims.
LENGTH RULE: the spoken narration (all "say" texts together) must stay between {min_words} and
{max_words} words. It is now {words} words. Never make it shorter than {min_words} words.
SCRIPT RULE: write only in Tamil script (plus English technical terms). No Bengali, Malayalam,
Kannada, Telugu or Hindi letters anywhere.
Return ONLY the corrected JSON."""

# Letters of other Indian scripts (Devanagari..Oriya, Telugu..Sinhala). Tamil (U+0B80-0BFF) is not included.
OTHER_INDIC = re.compile(r"[\u0900-\u0B7F\u0C00-\u0DFF]+")


def _scrub(obj, removed):
    """Remove stray non-Tamil Indian letters from every text in the script (Gemini sometimes slips them in)."""
    if isinstance(obj, str):
        found = OTHER_INDIC.findall(obj)
        if not found:
            return obj
        removed.extend(found)
        return re.sub(r"[ \t]{2,}", " ", OTHER_INDIC.sub("", obj)).strip()
    if isinstance(obj, list):
        return [_scrub(x, removed) for x in obj]
    if isinstance(obj, dict):
        return {k: _scrub(v, removed) for k, v in obj.items()}
    return obj


TERM_MAP_FILE = Path(__file__).resolve().parent.parent / "data" / "term_map.json"


def _load_terms():
    try:
        terms = json.loads(TERM_MAP_FILE.read_text(encoding="utf-8")).get("terms", {})
    except (OSError, ValueError) as e:
        print(f"Term map not loaded ({e}); Tamil-letter terms will not be converted")
        return None
    if not terms:
        return None
    alt = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    # not inside a longer Tamil word on the left; a Tamil suffix on the right becomes "-suffix"
    return terms, re.compile(rf"(?<![\u0B80-\u0BFF])({alt})([\u0B80-\u0BFF]?)")


TERMS = _load_terms()


def _english_terms(obj, changed):
    """Tamil-letter spellings of technical terms -> English letters (கிளவுட்ல -> Cloud-ல)."""
    if TERMS is None:
        return obj
    if isinstance(obj, str):
        terms, rx = TERMS

        def repl(m):
            changed.append(m.group(1))
            return terms[m.group(1)] + ("-" + m.group(2) if m.group(2) else "")
        return rx.sub(repl, obj)
    if isinstance(obj, list):
        return [_english_terms(x, changed) for x in obj]
    if isinstance(obj, dict):
        return {k: _english_terms(v, changed) for k, v in obj.items()}
    return obj


def _words(data):
    return sum(len(str(st.get("say", "")).split())
               for s in data.get("segments", []) for st in (s.get("steps") or []))

FOCUS_RE = re.compile(r"^(heading|none|point:\d+|node:.+|flow:[^>]+>.+|cmd:\d+)$")


def _after(unit):
    if unit["next_subtopics"]:
        return "Next part of this lesson will cover: " + ", ".join(unit["next_subtopics"])
    if unit["next_lesson"]:
        return "This lesson ends here. Next lesson: " + unit["next_lesson"]["title_en"]
    return "This is the final class of the course."


def _clean_focus(focus, seg):
    f = str(focus or "none").strip()
    if not FOCUS_RE.match(f):
        return "none"
    if f.startswith("point:"):
        n = int(f.split(":")[1])
        return f if 1 <= n <= len(seg["slide_points"]) else "none"
    ids = {str(n.get("id")) for n in seg["diagram"]["nodes"]}
    if f.startswith("node:"):
        return f if f[5:] in ids else "none"
    if f.startswith("flow:"):
        a, b = f[5:].split(">", 1)
        return f"flow:{a.strip()}>{b.strip()}" if a.strip() in ids and b.strip() in ids and a.strip() != b.strip() else "none"
    if f.startswith("cmd:"):
        n = int(f.split(":")[1])
        return f if 1 <= n <= len(seg.get("commands") or []) else "none"
    return f


def _commands(raw):
    """1-3 safe-looking commands with short outputs; anything odd is dropped."""
    out = []
    for c in raw or []:
        if len(out) == 3:
            break
        if not isinstance(c, dict):
            continue
        cmd = " ".join(str(c.get("cmd") or "").split())[:70]
        if not cmd or re.search(r"\brm\s+-rf|\bshutdown\b|\breboot\b|\bmkfs|\bdd\s+if=|\bdelete\b", cmd, re.I):
            continue
        lines = c.get("output") or []
        if isinstance(lines, str):
            lines = lines.splitlines()
        out.append({"cmd": cmd, "output": [str(x)[:90] for x in lines if str(x).strip()][:6]})
    return out


def _quiz_steps(s, steps):
    """Question -> 5-second countdown (silent) -> answer highlighted. Turns a bad quiz into a concept slide."""
    pts = s["slide_points"][:3]
    try:
        ans = int(s.get("answer"))
    except (TypeError, ValueError):
        ans = 0
    if len(pts) < 2 or not 1 <= ans <= len(pts):
        s["type"] = "concept"
        return steps
    s["slide_points"], s["answer"] = pts, ans
    question = dict(steps[0], focus="heading")
    reveal = [dict(st) for st in steps[1:]] or [{"say": f"சரியான பதில்... {pts[ans - 1]}"}]
    reveal[0]["focus"] = f"point:{ans}"
    countdown = [{"focus": f"countdown:{n}", "say": "", "silent": 1.0} for n in (5, 4, 3, 2, 1)]
    return [question] + countdown + reveal


def _check(data):
    if isinstance(data, list):                         # some backup models wrap the object in [ ... ]
        data = next((d for d in data if isinstance(d, dict)), data)
    if not isinstance(data, dict):
        raise ValueError(f"Gemini returned {type(data).__name__}, expected a JSON object")
    removed = []
    data = _scrub(data, removed)
    if removed:
        print(f"Removed stray non-Tamil letters: {removed[:10]}")
    changed = []
    data = _english_terms(data, changed)
    if changed:
        print(f"Tamil-letter terms changed to English: {sorted(set(changed))[:15]}")
    for key in ("video_title", "description", "tags", "segments", "summary_for_next_class"):
        if not data.get(key):
            raise ValueError(f"Gemini output missing '{key}'")
    data["hook"] = str(data.get("hook") or "").strip()
    data["title_topic"] = str(data.get("title_topic") or "").strip()[:45]
    data["thumb_text"] = str(data.get("thumb_text") or "").strip()[:40]
    data["thumb_sub"] = str(data.get("thumb_sub") or "").strip()[:40]
    for s in data["segments"]:
        s.setdefault("type", "concept")
        s["slide_points"] = [str(p) for p in (s.get("slide_points") or [])][:4]
        d = s.get("diagram") or {}
        s["diagram"] = {"nodes": d.get("nodes") or [], "edges": d.get("edges") or []}
        s["commands"] = _commands(s.get("commands")) if s["type"] == "terminal" else []
        if s["type"] == "terminal" and not s["commands"]:
            s["type"] = "concept"
        docs = str(s.get("docs") or "").strip()
        s["docs"] = docs if s["type"] == "portal_steps" and docs in DOCS else ""
        steps = s.get("steps") or []
        if not steps and s.get("narration"):            # old format fallback
            steps = [{"focus": "none", "say": s["narration"]}]
        steps = [{"focus": _clean_focus(st.get("focus"), s), "say": str(st.get("say", "")).strip()}
                 for st in steps if str(st.get("say", "")).strip()]
        if not steps:
            raise ValueError("A segment has no spoken steps")
        for n in s["diagram"]["nodes"]:
            if str(n.get("icon") or "").strip().lower() not in ICONS:
                n["icon"] = ""
            else:
                n["icon"] = str(n["icon"]).strip().lower()
        if s["type"] == "quiz":
            steps = _quiz_steps(s, steps)
        s["steps"] = steps
        s["narration"] = " ".join(st["say"] for st in steps)
    return data


def generate(unit):
    l, m = unit["lesson"], unit["module"]
    practice = (f"PRACTICE TASK FOR STUDENTS (add a 'practice' segment): {unit['practice_task']}\n"
                if unit.get("practice_task") else "")
    prompt = PROMPT.format(
        course_title=unit["course_title"], module_no=m["module_no"], module_title=m["title"],
        lesson_no=unit["global_lesson_no"], lesson_title=f"{l['title_en']} / {l['title_ta']}",
        part_no=unit["part_no"], total_parts=unit["total_parts"],
        subtopics=", ".join(unit["subtopics"]), previous_summary=unit["previous_summary"],
        after=_after(unit), practice=practice, icon_keys=ICON_KEYS, docs_list=DOCS_LIST)
    return _check(ask_json(prompt, temperature=0.7))


def fix(data, issues):
    slim = json.loads(json.dumps(data))
    for s in slim["segments"]:
        s.pop("narration", None)
    current = json.dumps(slim, ensure_ascii=False, indent=2)
    prompt = FIX_PROMPT.format(issues=issues, current=current, words=_words(data),
                               min_words=MIN_WORDS, max_words=MAX_WORDS)
    return _check(ask_json(prompt, temperature=0.3))
