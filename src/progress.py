"""Which lesson / part comes next."""
import json

from config import PROGRESS, SYLLABUS


def load():
    if not SYLLABUS.exists():
        raise SystemExit("No syllabus yet. Run the workflow with mode = syllabus first.")
    syl = json.loads(SYLLABUS.read_text(encoding="utf-8"))
    prog = json.loads(PROGRESS.read_text(encoding="utf-8"))
    return syl, prog


def save(prog):
    PROGRESS.write_text(json.dumps(prog, ensure_ascii=False, indent=2), encoding="utf-8")


def _flat(syl):
    return [(m, l) for m in syl["modules"] for l in m["lessons"]]


def _chunks(items, n):
    n = max(1, min(n, len(items)))
    size, extra = divmod(len(items), n)
    out, i = [], 0
    for k in range(n):
        step = size + (1 if k < extra else 0)
        out.append(items[i:i + step])
        i += step
    return out


def _parts(lesson, prog, idx):
    """Subtopics per part: an automatic split (saved in progress) wins over the syllabus plan."""
    saved = prog.get("splits", {}).get(str(idx))
    return saved if saved else _chunks(lesson["subtopics"], int(lesson.get("parts", 1)))


def split_current(syl, prog, unit):
    """Video too long: split the current part's subtopics into two parts (same order).
    Returns False when the part has only one subtopic and cannot be split."""
    if len(unit["subtopics"]) < 2:
        return False
    idx = prog["lesson_index"]
    lesson = _flat(syl)[idx][1]
    parts = [list(p) for p in _parts(lesson, prog, idx)]
    p = unit["part_no"]
    chunk = parts[p - 1]
    half = (len(chunk) + 1) // 2
    parts[p - 1:p] = [chunk[:half], chunk[half:]]
    prog.setdefault("splits", {})[str(idx)] = parts
    return True


def course_complete(syl, prog):
    """True when every lesson of the syllabus has been uploaded."""
    return prog["lesson_index"] >= len(_flat(syl))


def current_unit(syl, prog):
    lessons = _flat(syl)
    idx = prog["lesson_index"]
    if idx >= len(lessons):
        raise SystemExit("COURSE COMPLETE - all lessons uploaded. Nothing to do.")
    module, lesson = lessons[idx]
    parts = _parts(lesson, prog, idx)
    p = min(prog["part"], len(parts))
    nxt_lesson = lessons[idx + 1][1] if idx + 1 < len(lessons) else None
    return {
        "course_title": syl["course_title"],
        "module": module,
        "lesson": lesson,
        "global_lesson_no": idx + 1,
        "part_no": p,
        "total_parts": len(parts),
        "subtopics": parts[p - 1],
        "next_subtopics": parts[p] if p < len(parts) else None,
        "next_lesson": nxt_lesson,
        "previous_summary": prog.get("last_summary") or "This is the very first class.",
        # practice task only in the last part of a lesson
        "practice_task": lesson.get("practice_task") if p == len(parts) else None,
    }


def advance(prog, unit, summary, video_id, title):
    prog["history"].append({"lesson_index": prog["lesson_index"], "part": unit["part_no"],
                            "title": title, "video_id": video_id})
    prog["last_summary"] = summary
    if unit["part_no"] < unit["total_parts"]:
        prog["part"] = unit["part_no"] + 1
    else:
        prog["lesson_index"] += 1
        prog["part"] = 1
