"""Checks every class script before it is turned into a video (Prompt 3 + code checks)."""
import re

from config import MAX_WORDS, MIN_WORDS
from gemini import ask_json

TAMIL = re.compile(r"[஀-௿]")
OTHER_INDIC = re.compile(r"[ऀ-୿ఀ-෿]")
LATIN = re.compile(r"[A-Za-z]")

PROMPT = """You are a senior Microsoft Azure trainer reviewing a Tamil lesson script for beginners.
Lesson: {lesson}
Subtopics this video must teach: {subtopics}

Script (one block per slide):
{script}

Check:
1. Technical accuracy: any wrong, outdated or invented Azure fact?
   (old names like "Azure Active Directory" instead of "Microsoft Entra ID" count as errors)
2. Coverage: does it teach ALL listed subtopics, and nothing from much later lessons?
3. Beginner clarity: is every new term explained simply with an example?
4. Quiz: is the marked correct answer really correct, and are the other options clearly wrong?
5. Terminal commands: correct syntax, safe/read-only, and realistic example output?
6. Spelling for the voice: is any English technical term written in Tamil letters
   (for example கிளவுட் instead of Cloud, சர்வர் instead of Server)? List each one; they must be English letters.
Simplified explanations are fine as long as nothing said is wrong.

Return ONLY JSON: {{"approved": true or false, "issues": "list every problem in English, empty if none"}}"""


def word_count(data):
    return sum(len(s["narration"].split()) for s in data["segments"])


def code_checks(data):
    text = " ".join([data["video_title"], data["description"], data.get("hook", ""),
                     data.get("title_topic", ""), data.get("thumb_text", "")] +
                    [s["narration"] for s in data["segments"]])
    bad = OTHER_INDIC.findall(text)
    if bad:
        return False, f"Contains non-Tamil Indian script ('{''.join(bad[:6])}'). Use Tamil script only."
    narr = " ".join(s["narration"] for s in data["segments"])
    tamil, latin = len(TAMIL.findall(narr)), len(LATIN.findall(narr))
    if tamil == 0 or tamil / (tamil + latin) < 0.45:
        return False, "Narration is not mainly Tamil. Write narration in Tamil; keep only technical terms in English."
    words = word_count(data)
    if not MIN_WORDS <= words <= MAX_WORDS:
        return False, f"Narration has {words} words; it must be {MIN_WORDS}-{MAX_WORDS} words."
    if len(data["segments"]) < 5:
        return False, "Too few segments; use at least 5 slides."
    return True, ""


def _block(s):
    text = f"[{s['type']}] {s['slide_heading']}\n{s['narration']}"
    if s["type"] == "quiz":
        opts = " | ".join(f"{i}) {p}" for i, p in enumerate(s["slide_points"], 1))
        text += f"\nQUIZ OPTIONS: {opts}\nMARKED CORRECT ANSWER: {s.get('answer')}"
    for c in s.get("commands") or []:
        text += f"\nCOMMAND: {c['cmd']}\nOUTPUT: " + " / ".join(c["output"])
    return text


def review(data, unit):
    ok, issue = code_checks(data)
    if not ok:
        return False, issue
    script = "\n\n".join(_block(s) for s in data["segments"])
    result = ask_json(PROMPT.format(lesson=unit["lesson"]["title_en"],
                                    subtopics=", ".join(unit["subtopics"]), script=script),
                      temperature=0.1)
    if isinstance(result, list):                       # some models wrap the object in [ ... ]
        result = next((r for r in result if isinstance(r, dict)), {})
    if not isinstance(result, dict):
        result = {}
    issues = result.get("issues", "")
    if isinstance(issues, list):                       # "issues" may come back as a list
        issues = "; ".join(str(i) for i in issues)
    if not result:                                     # unusable answer = not approved, so a fix round runs
        return False, "Reviewer returned no usable result; re-check the script."
    return bool(result.get("approved")), str(issues or "")
