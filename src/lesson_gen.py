"""Professor-style Tamil class script (Prompt 2) + fix step."""
import json

from gemini import ask_json

PROMPT = """You are a friendly, experienced Tamil college professor teaching Microsoft Azure
to beginners in a classroom. Students may have no IT background. Channel: "Azure Tamizha".

COURSE: {course_title}
MODULE {module_no}: {module_title}
LESSON {lesson_no}: {lesson_title}
THIS VIDEO: Part {part_no} of {total_parts}
COVER ONLY THESE SUBTOPICS NOW: {subtopics}
PREVIOUS CLASS SUMMARY: {previous_summary}
AFTER THIS VIDEO: {after}

SPEAKING STYLE (very important - it will be read aloud by a male Tamil voice):
- Natural SPOKEN Tamil (பேச்சுத் தமிழ்), like a real classroom, not book Tamil.
- Technical terms stay in English letters (Virtual Machine, Resource Group, Subscription...).
- Short sentences. Use "..." for natural pauses.
- Talk TO the students: "நீங்க யோசிச்சு பாருங்க...", "சரியா?", "புரியுதா?"
- Explain every new term with an everyday Tamil Nadu example
  (rented house vs own house, EB bill, bank locker, tea shop, bus pass, apartment...).
- One idea at a time: explain -> example -> why it matters in a real IT job.
- Never use Hindi, Malayalam, Telugu, Kannada or any other Indian script.
- No politics, religion, or jokes about people.

TEACHING STRUCTURE - a list of segments, each segment = one slide. Use these types:
- "concept": what it is, in simple words
- "analogy": an everyday Tamil Nadu example
- "architecture": a simple diagram (fill "diagram" with 3-8 nodes and edges)
- "scenario": a FICTIONAL company (e.g. a Chennai online textile shop) - their problem and the Azure solution
- "portal_steps": how it is done in the Azure portal, step by step (only when the subtopic is a service you create)
- "interview": one common interview question and a short answer
Order: 1 opening segment (type "concept"; if part > 1 start with "போன class-ல நாம ... பார்த்தோம்"),
then 6-10 teaching segments (include at least one "analogy", and an "architecture" and a "scenario"
whenever the topic allows), then 1 recap segment (type "concept", 3 key points) that also asks one
question for students to answer in the comments and says what comes in the next class.

ACCURACY: only correct, current Azure information. No exact prices or limits unless certain;
say "roughly" or skip. Never invent features.

LENGTH: 600-850 Tamil words in total across all narrations (5-8 minutes spoken).

Return ONLY JSON:
{{
 "video_title": "Tamil + English title, max 90 characters, e.g. 'Azure Tamil Class 3 | Resource Group என்றால் என்ன? (Part 1)'",
 "description": "3-4 Tamil sentences: what students will learn",
 "tags": ["azure tamil", "azure in tamil", "... 8-12 tags"],
 "segments": [
   {{"type": "concept",
     "slide_heading": "short English heading",
     "slide_points": ["max 4 short points"],
     "diagram": {{"nodes": [{{"id": "user", "label": "Users"}}], "edges": [["user", "vm", "HTTPS"]]}},
     "narration": "Tamil spoken text for this slide"}}
 ],
 "summary_for_next_class": "2-3 English sentences of what was taught",
 "student_question": "one Tamil question for the comments"
}}
For non-architecture segments set "diagram" to {{"nodes": [], "edges": []}}."""

FIX_PROMPT = """A reviewer found problems in this Tamil Azure class script:
ISSUES: {issues}

Current JSON:
{current}

Rewrite the JSON so every issue is fixed. Keep the same lesson, subtopics, style, structure
and JSON format. Do not add new risky claims. Return ONLY the corrected JSON."""


def _after(unit):
    if unit["next_subtopics"]:
        return "Next part of this lesson will cover: " + ", ".join(unit["next_subtopics"])
    if unit["next_lesson"]:
        return "This lesson ends here. Next lesson: " + unit["next_lesson"]["title_en"]
    return "This is the final class of the course."


def _check(data):
    for key in ("video_title", "description", "tags", "segments", "summary_for_next_class"):
        if not data.get(key):
            raise ValueError(f"Gemini output missing '{key}'")
    for s in data["segments"]:
        s.setdefault("slide_points", [])
        s["slide_points"] = s["slide_points"][:4]
        d = s.get("diagram") or {}
        s["diagram"] = {"nodes": d.get("nodes", []), "edges": d.get("edges", [])}
        if not s.get("narration", "").strip():
            raise ValueError("A segment has empty narration")
    return data


def generate(unit):
    l, m = unit["lesson"], unit["module"]
    prompt = PROMPT.format(
        course_title=unit["course_title"], module_no=m["module_no"], module_title=m["title"],
        lesson_no=unit["global_lesson_no"], lesson_title=f"{l['title_en']} / {l['title_ta']}",
        part_no=unit["part_no"], total_parts=unit["total_parts"],
        subtopics=", ".join(unit["subtopics"]), previous_summary=unit["previous_summary"],
        after=_after(unit))
    return _check(ask_json(prompt, temperature=0.7))


def fix(data, issues):
    current = json.dumps(data, ensure_ascii=False, indent=2)
    return _check(ask_json(FIX_PROMPT.format(issues=issues, current=current), temperature=0.3))
