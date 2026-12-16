"""Slides + voice + small Tamil subtitles -> 1920x1080 class video."""
import re

from tts import silence
from utils import duration, run

TITLE_SECONDS, END_SECONDS = 4, 6

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans Tamil,40,&H00FFFFFF,&H000000FF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,3,10,0,2,160,160,90,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _ts(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{(cs // 6000) % 60:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"


def _sentences(text):
    parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+|\.\.\.\s*", text) if p.strip()]
    out = []
    for p in parts:                       # keep subtitles short (about 12 words)
        words = p.split()
        for i in range(0, len(words), 12):
            out.append(" ".join(words[i:i + 12]))
    return out or [text]


def _subtitle_events(text, start, seconds):
    sents = _sentences(text)
    total = sum(len(s) for s in sents) or 1
    t, events = start, []
    for s in sents:
        d = seconds * len(s) / total
        clean = s.replace("{", "(").replace("}", ")").replace("\n", " ")
        events.append(f"Dialogue: 0,{_ts(t)},{_ts(t + d)},Default,,0,0,0,,{clean}")
        t += d
    return events


def _clip(png, seconds, out):
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-i", str(png), "-t", f"{seconds:.3f}",
         "-vf", "scale=1920:1080,setsar=1", "-c:v", "libx264", "-preset", "veryfast",
         "-tune", "stillimage", "-pix_fmt", "yuv420p", "-an", str(out)])


def make_video(title_png, slide_pngs, end_png, voices, segments, workdir):
    """Returns (final_path, chapters) where chapters = [(start_seconds, heading)]."""
    clips, audio, events, chapters = [], [], [], [(0.0, "Introduction")]
    t = 0.0

    clips.append((title_png, TITLE_SECONDS))
    audio.append(silence(TITLE_SECONDS, workdir / "sil_title.wav"))
    t += TITLE_SECONDS
    for png, (wav, secs), seg in zip(slide_pngs, voices, segments):
        clips.append((png, secs))
        audio.append(wav)
        events += _subtitle_events(seg["narration"], t, secs)
        chapters.append((t, seg["slide_heading"]))
        t += secs
    clips.append((end_png, END_SECONDS))
    audio.append(silence(END_SECONDS, workdir / "sil_end.wav"))

    names = []
    for k, (png, secs) in enumerate(clips):
        out = workdir / f"clip_{k:03d}.mp4"
        _clip(png, secs, out)
        names.append(out.name)
    (workdir / "clips.txt").write_text("".join(f"file '{n}'\n" for n in names), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "clips.txt", "-c", "copy", "video.mp4"], cwd=workdir)
    (workdir / "audio.txt").write_text("".join(f"file '{a.name}'\n" for a in audio), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "audio.txt", "-c", "copy", "audio.wav"], cwd=workdir)
    (workdir / "subs.ass").write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")

    run(["ffmpeg", "-y", "-i", "video.mp4", "-i", "audio.wav", "-vf", "ass=subs.ass",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
         "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", "final.mp4"], cwd=workdir)
    final = workdir / "final.mp4"
    print(f"Video ready: {duration(final) / 60:.1f} min")
    return final, chapters
