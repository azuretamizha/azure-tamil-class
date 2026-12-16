"""Generate the full course plan once (Prompt 1). The user reviews data/syllabus.md."""
import json

from config import PROGRESS, SYLLABUS, SYLLABUS_MD
from gemini import ask_json

PROMPT = """You are an expert Microsoft Azure trainer and curriculum designer.

Create a complete Azure course for Tamil-speaking beginners with ZERO cloud knowledge
(college students, freshers, non-IT people moving to IT).

Order the course from absolute basics to job-ready level:
1. Computer & networking basics needed for cloud (server, IP address, DNS, storage, OS, virtualization)
2. Cloud concepts (what is cloud, IaaS/PaaS/SaaS, public/private/hybrid, shared responsibility, pricing models)
3. Azure fundamentals (AZ-900 level: regions, availability zones, subscriptions, management groups,
   resource groups, Azure portal / CLI basics, identity, security, governance, cost management)
4. Core services in depth (Virtual Machines, Storage accounts, Virtual Networks, Load Balancer,
   App Service, Azure SQL / Cosmos DB, Microsoft Entra ID, RBAC, Azure Monitor, Backup)
5. Administrator basics (AZ-104 level concepts)

Rules:
- Use CURRENT official names (e.g. "Microsoft Entra ID", not "Azure Active Directory").
- Every lesson must build only on earlier lessons.
- Each lesson has 3-8 subtopics in teaching order.
- One "part" = one 5-8 minute video (about 600-850 spoken words).
  Estimate how many parts each lesson needs (1-3).
- Aim for 35-50 lessons in total.

Return ONLY JSON:
{
 "course_title": "...",
 "modules": [
  {"module_no": 1, "title": "...",
   "lessons": [
    {"lesson_no": 1, "title_en": "...", "title_ta": "Tamil title",
     "objectives": ["..."],
     "subtopics": ["..."],
     "parts": 1}
   ]}
 ]
}"""


def to_markdown(syl):
    out = [f"# {syl['course_title']}\n"]
    total_lessons = total_parts = 0
    for m in syl["modules"]:
        out.append(f"\n## Module {m['module_no']}: {m['title']}\n")
        for l in m["lessons"]:
            total_lessons += 1
            total_parts += int(l.get("parts", 1))
            out.append(f"### Lesson {l['lesson_no']}: {l['title_en']} / {l['title_ta']}  "
                       f"({l.get('parts', 1)} part(s))")
            out.extend(f"- {s}" for s in l["subtopics"])
            out.append("")
    out.insert(1, f"\n**{total_lessons} lessons, {total_parts} videos** "
                  f"(about {total_parts // 5 + 1} days at 5 videos/day)\n")
    return "\n".join(out)


def main():
    if PROGRESS.exists():
        prog = json.loads(PROGRESS.read_text(encoding="utf-8"))
        if prog.get("history"):
            raise SystemExit("Course already started - refusing to regenerate the syllabus.")
    syl = ask_json(PROMPT, temperature=0.3)
    if not syl.get("modules"):
        raise SystemExit("Gemini returned an empty syllabus.")
    SYLLABUS.write_text(json.dumps(syl, ensure_ascii=False, indent=2), encoding="utf-8")
    SYLLABUS_MD.write_text(to_markdown(syl), encoding="utf-8")
    print(to_markdown(syl))


if __name__ == "__main__":
    main()
