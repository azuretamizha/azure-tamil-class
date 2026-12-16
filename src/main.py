"""One run = the next Azure class: script -> review -> voice -> slides -> video -> upload."""
import json
import shutil

import progress
from assemble import make_video
from config import DRY_RUN, MAX_SECONDS, MIN_SECONDS, OUT
from lesson_gen import fix, generate
from review import code_checks, review
from slides import build_slides, thumbnail
from tts import narrate, narrate_hook
from utils import duration


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    syl, prog = progress.load()
    unit = progress.current_unit(syl, prog)
    print(f"=== Lesson {unit['global_lesson_no']}: {unit['lesson']['title_en']} "
          f"| Part {unit['part_no']}/{unit['total_parts']} | {unit['subtopics']}")

    data = generate(unit)
    for check in range(4):                     # 1 review + up to 3 fixes
        ok, issues = review(data, unit)
        print(f"--- Review {check + 1}: approved={ok} {issues}")
        if ok:
            break
        if check == 3:
            raise SystemExit("Script not approved after 3 fixes. Nothing uploaded; same class will retry next run.")
        data = fix(data, issues)
    (OUT / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    hook = narrate_hook(data.get("hook"), OUT / "audio")
    voices = narrate(data["segments"], OUT / "audio")
    title_png, frames, end_png = build_slides(unit, data, OUT / "slides")
    thumb_png = thumbnail(unit, data, OUT / "slides")
    shutil.copy(thumb_png, OUT / "thumbnail.png")
    final, chapters = make_video(title_png, frames, end_png, voices, data["segments"], OUT / "slides",
                                 hook=hook, hook_text=data.get("hook", ""))

    # Final safety gate
    ok, issue = code_checks(data)
    if not ok:
        raise SystemExit(f"BLOCKED: {issue} Nothing uploaded.")
    length = duration(final)
    if not MIN_SECONDS <= length <= MAX_SECONDS:
        raise SystemExit(f"BLOCKED: video is {length / 60:.1f} min (allowed 3-15). Nothing uploaded.")
    shutil.copy(final, OUT / "final.mp4")

    if DRY_RUN:
        print("DRY RUN: upload skipped, progress not changed. Download the video from Artifacts.")
        return

    from upload import upload
    vid = upload(final, thumb_png, data, chapters, unit, prog)
    progress.advance(prog, unit, data["summary_for_next_class"], vid, data["video_title"])
    progress.save(prog)


if __name__ == "__main__":
    main()
