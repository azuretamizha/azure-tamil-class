"""Steps -> video: each step shows the highlighted slide, then smoothly zooms in on the
focused part while it is explained. Small Tamil subtitles at the bottom."""
import re

from tts import silence
from utils import duration, run

TITLE_SECONDS, END_SECONDS = 2, 5    # title is only silent when there is no hook
XFADE = 0.6
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-pix_fmt", "yuv420p",
       "-r", "30", "-an"]
NORM = "scale=1920:1080,setsar=1,fps=30,format=yuv420p"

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


def _chunks(text):
    parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+|\.\.\.\s*", text) if p.strip()]
    out = []
    for p in parts:
        words = p.split()
        for i in range(0, len(words), 12):
            out.append(" ".join(words[i:i + 12]))
    return out or [text]


def _subs(text, start, seconds):
    chunks = _chunks(text)
    total = sum(len(c) for c in chunks) or 1
    t, events = start, []
    for c in chunks:
        d = seconds * len(c) / total
        clean = c.replace("{", "(").replace("}", ")").replace("\n", " ")
        events.append(f"Dialogue: 0,{_ts(t)},{_ts(t + d)},Default,,0,0,0,,{clean}")
        t += d
    return events


def _still(png, seconds, out):
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-t", f"{seconds:.3f}", "-i", str(png),
         "-vf", NORM, "-t", f"{seconds:.3f}"] + ENC + [str(out)])


def _step_clip(full, zoom, seconds, out):
    """Highlighted slide first, then a smooth zoom onto the focused part."""
    if zoom is None or seconds < 2.4:
        return _still(full, seconds, out)
    a = min(max(seconds * 0.3, 1.0), 2.5)          # time on the full slide
    b = seconds - a + XFADE
    for transition in ("zoomin", "fade"):
        try:
            run(["ffmpeg", "-y",
                 "-loop", "1", "-framerate", "30", "-t", f"{a:.3f}", "-i", str(full),
                 "-loop", "1", "-framerate", "30", "-t", f"{b:.3f}", "-i", str(zoom),
                 "-filter_complex",
                 f"[0:v]{NORM}[a];[1:v]{NORM}[b];"
                 f"[a][b]xfade=transition={transition}:duration={XFADE}:offset={a - XFADE:.3f}[v]",
                 "-map", "[v]", "-t", f"{seconds:.3f}"] + ENC + [str(out)])
            return
        except RuntimeError as e:
            print(f"xfade {transition} failed: {str(e)[-300:]}")
    _still(zoom, seconds, out)


def make_video(title_png, frames, end_png, voices, segments, workdir, hook=None, hook_text=""):
    """Returns (final_path, chapters) where chapters = [(start_seconds, heading)].
    hook = (wav, seconds): spoken over the title screen, so the video starts talking at once."""
    clips, audio, events, chapters = [], [], [], [(0.0, "Introduction")]
    k, t = 0, 0.0

    def add_clip(builder, *args):
        nonlocal k
        out = workdir / f"clip_{k:04d}.mp4"
        builder(*args, out)
        clips.append(out.name)
        k += 1

    if hook:
        hook_wav, hook_secs = hook
        add_clip(_still, title_png, hook_secs)
        audio.append(hook_wav)
        events += _subs(hook_text, 0.0, hook_secs)
        t += hook_secs
    else:
        add_clip(_still, title_png, TITLE_SECONDS)
        audio.append(silence(TITLE_SECONDS, workdir / "sil_title.wav"))
        t += TITLE_SECONDS
    for seg, seg_frames, seg_voices in zip(segments, frames, voices):
        chapters.append((t, seg["slide_heading"]))
        for step, (full, zoom), (wav, secs) in zip(seg["steps"], seg_frames, seg_voices):
            add_clip(_step_clip, full, zoom, secs)
            audio.append(wav)
            events += _subs(step["say"], t, secs)
            t += secs
    add_clip(_still, end_png, END_SECONDS)
    audio.append(silence(END_SECONDS, workdir / "sil_end.wav"))

    (workdir / "clips.txt").write_text("".join(f"file '{n}'\n" for n in clips), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "clips.txt", "-c", "copy", "video.mp4"], cwd=workdir)
    (workdir / "audio.txt").write_text("".join(f"file '{a.name}'\n" for a in audio), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "audio.txt", "-c", "copy", "audio.wav"], cwd=workdir)
    (workdir / "subs.ass").write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")

    run(["ffmpeg", "-y", "-i", "video.mp4", "-i", "audio.wav", "-vf", "ass=subs.ass",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", "final.mp4"], cwd=workdir)
    final = workdir / "final.mp4"
    print(f"Video ready: {duration(final) / 60:.1f} min, {len(clips)} clips")
    return final, chapters
