"""One run = the next Azure class: script -> review -> voice -> slides -> video -> upload."""
import json
import shutil

import progress
from assemble import make_video
from config import DRY_RUN, MAX_SECONDS, MAX_WORDS, MIN_SECONDS, OUT, OUTRO_TEXT
from docs_shots import attach as attach_docs_shots
from lesson_gen import fix, generate
from review import code_checks, review, word_count
from slides import build_slides, outro_slides, thumbnail
from tts import narrate, narrate_hook, narrate_outro
from utils import duration


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    syl, prog = progress.load()
    if progress.course_complete(syl, prog):    # nothing left to make: end green, not red
        print("COURSE COMPLETE - all lessons are uploaded. Nothing to do; this run ends successfully.")
        return
    unit = progress.current_unit(syl, prog)
    print(f"=== Lesson {unit['global_lesson_no']}: {unit['lesson']['title_en']} "
          f"| Part {unit['part_no']}/{unit['total_parts']} | {unit['subtopics']}")

    if not DRY_RUN:                            # never upload the same class twice
        try:
            from upload import find_existing
            vid, title = find_existing(unit, prog)
        except Exception as e:
            vid = None
            print(f"Duplicate check skipped ({str(e)[-300:]})")
        if vid:
            print(f"ALREADY UPLOADED: https://youtu.be/{vid} ({title}). Recording it in progress, no new upload.")
            summary = "Students learned about " + ", ".join(map(str, unit["subtopics"])) + "."
            progress.advance(prog, unit, summary, vid, title)
            progress.save(prog)
            return
        print(f"No existing upload for Class {unit['global_lesson_no']} Part {unit['part_no']}")

    split_done = False
    while True:
        try:
            data, final, chapters, thumb_png = make_class(unit, prog)
            break
        except TooLong as e:
            if not progress.split_current(syl, prog, unit):
                raise SystemExit(f"BLOCKED: class too long ({e}) and cannot split (this part has only one "
                                 "subtopic). Nothing uploaded; same class will retry next run.")
            if split_done:                     # still too long after one split: save the new split, stop here
                nxt = progress.current_unit(syl, prog)
                msg = (f"STILL TOO LONG ({e}) -> split again. Next run makes Part "
                       f"{nxt['part_no']}/{nxt['total_parts']}: {nxt['subtopics']}. Nothing uploaded this run.")
                if DRY_RUN:
                    print(f"DRY RUN: {msg} (split not saved)")
                    return
                progress.save(prog)            # the workflow commits it; the run ends as success
                print(msg)
                return
            split_done = True
            unit = progress.current_unit(syl, prog)
            print(f"TOO LONG ({e}) -> split into more parts. Now making "
                  f"Part {unit['part_no']}/{unit['total_parts']}: {unit['subtopics']}")

    if DRY_RUN:
        print("DRY RUN: upload skipped, progress not changed. Download the video from Artifacts.")
        return

    from upload import upload
    vid = upload(final, thumb_png, data, chapters, unit, prog)
    progress.advance(prog, unit, data["summary_for_next_class"], vid, data["video_title"])
    progress.save(prog)


class TooLong(Exception):
    """The class does not fit in one video; main() splits the part and tries again."""


def make_class(unit, prog):
    """Script -> review -> voice -> slides -> checked video. Raises TooLong if it does not fit."""
    shutil.rmtree(OUT, ignore_errors=True)     # clean start (also after a split)
    OUT.mkdir(parents=True)
    data = generate(unit)
    for check in range(4):                     # 1 review + up to 3 fixes
        ok, issues = review(data, unit)
        print(f"--- Review {check + 1}: approved={ok} {issues}")
        if ok:
            break
        words = word_count(data)
        if check >= 1 and words > MAX_WORDS:   # still too long after one shortening attempt
            raise TooLong(f"narration still {words} words after {check} fix(es); limit {MAX_WORDS}")
        if check == 3:
            raise SystemExit("Script not approved after 3 fixes. Nothing uploaded; same class will retry next run.")
        data = fix(data, issues)
    try:                                       # Phase 3: real portal screenshots (never stops the class)
        attach_docs_shots(data, OUT / "docs")
    except Exception as e:
        data["docs_used"] = []
        print(f"Portal screenshots skipped ({str(e)[-300:]})")
    (OUT / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    hook = narrate_hook(data.get("hook"), OUT / "audio")
    voices = narrate(data["segments"], OUT / "audio")
    title_png, frames, end_png = build_slides(unit, data, OUT / "slides")
    thumb_png = thumbnail(unit, data, OUT / "slides")
    shutil.copy(thumb_png, OUT / "thumbnail.png")
    outro = None
    try:                                       # the subscribe ending must never stop the class
        o_wav, o_secs = narrate_outro(OUTRO_TEXT, OUT / "audio")
        bg, bg_alt, kid = outro_slides(unit, data, OUT / "slides", len(prog.get("history", [])))
        outro = (bg, bg_alt, kid, o_wav, o_secs, OUTRO_TEXT)
        shutil.copy(bg, OUT / "outro.png")
    except Exception as e:
        print(f"Subscribe ending skipped ({str(e)[-300:]}); using the plain end slide")
    final, chapters = make_video(title_png, frames, end_png, voices, data["segments"], OUT / "slides",
                                 hook=hook, hook_text=data.get("hook", ""), outro=outro)

    # Final safety gate
    ok, issue = code_checks(data)
    if not ok:
        raise SystemExit(f"BLOCKED: {issue} Nothing uploaded.")
    length = duration(final)
    if length > MAX_SECONDS:
        raise TooLong(f"video is {length / 60:.1f} min; limit {MAX_SECONDS // 60} min")
    if length < MIN_SECONDS:
        raise SystemExit(f"BLOCKED: video is {length / 60:.1f} min (allowed 3-15). Nothing uploaded.")
    shutil.copy(final, OUT / "final.mp4")
    return data, final, chapters, thumb_png


if __name__ == "__main__":
    main()
