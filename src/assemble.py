"""Steps -> video: each step shows the highlighted slide, then smoothly zooms in on the
focused part while it is explained. Small Tamil subtitles at the bottom."""
import re

from slides import KID_X, KID_Y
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
        clean = c.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", " ")
        events.append(f"Dialogue: 0,{_ts(t)},{_ts(t + d)},Default,,0,0,0,,{clean}")
        t += d
    return events


FPS = 30


def _snap(seconds):
    """Length rounded to whole video frames, so every clip and its audio are exactly equal."""
    return max(1, round(seconds * FPS)) / FPS


def _list_line(path):
    """One line of an FFmpeg concat list: absolute path, quotes escaped."""
    p = path.resolve().as_posix().replace("'", "'\\''")
    return f"file '{p}'\n"


def _fit_audio(wav, seconds, out):
    """Pad/trim a voice file to exactly `seconds`, same format for every piece (44.1 kHz mono)."""
    run(["ffmpeg", "-y", "-i", str(wav), "-af", "apad", "-t", f"{seconds:.4f}",
         "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out)])
    return out


def _still(png, seconds, out):
    n = round(seconds * FPS)
    run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-t", f"{seconds + 0.5:.3f}",
         "-i", str(png), "-vf", NORM, "-frames:v", str(n)] + ENC + [str(out)])


def _step_clip(full, zoom, seconds, out):
    """Highlighted slide first, then a smooth zoom onto the focused part."""
    if zoom is None or seconds < 2.4:
        return _still(full, seconds, out)
    n = round(seconds * FPS)
    a = min(max(seconds * 0.3, 1.0), 2.5)          # time on the full slide
    b = seconds - a + XFADE + 0.5                  # a little extra; output is cut to n frames
    for transition in ("zoomin", "fade"):
        try:
            run(["ffmpeg", "-y",
                 "-loop", "1", "-framerate", str(FPS), "-t", f"{a:.3f}", "-i", str(full),
                 "-loop", "1", "-framerate", str(FPS), "-t", f"{b:.3f}", "-i", str(zoom),
                 "-filter_complex",
                 f"[0:v]{NORM}[a];[1:v]{NORM}[b];"
                 f"[a][b]xfade=transition={transition}:duration={XFADE}:offset={a - XFADE:.3f}[v]",
                 "-map", "[v]", "-frames:v", str(n)] + ENC + [str(out)])
            return
        except RuntimeError as e:
            print(f"xfade {transition} failed: {str(e)[-300:]}")
    _still(zoom, seconds, out)


def _flow_clip(png, coords, seconds, out):
    """A glowing packet travels along the highlighted arrow, again and again, while it is explained."""
    n = round(seconds * FPS)
    x1, y1, x2, y2 = coords
    period = 1.6
    px = f"{x1}+({x2}-{x1})*mod(t,{period})/{period}-20"
    py = f"{y1}+({y2}-{y1})*mod(t,{period})/{period}-20"
    dot = ("format=rgba,geq=r='255':g='185':b='0':"
           "a='if(lte(hypot(X-20,Y-20),15),255,if(lte(hypot(X-20,Y-20),20),110,0))'")
    try:
        run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-t", f"{seconds + 0.5:.3f}", "-i", str(png),
             "-f", "lavfi", "-i", f"color=c=black:s=40x40:r={FPS}:d={seconds + 0.5:.3f}",
             "-filter_complex", f"[0:v]{NORM}[a];[1:v]{dot}[p];[a][p]overlay=x='{px}':y='{py}'[o];[o]format=yuv420p[v]",
             "-map", "[v]", "-frames:v", str(n)] + ENC + [str(out)])
    except RuntimeError as e:
        print(f"Packet animation failed, using still: {str(e)[-300:]}")
        _still(png, seconds, out)


def _type_clip(stages, final, chars, seconds, out):
    """Terminal typing: the command appears letter by letter, then its output."""
    n = round(seconds * FPS)
    typing = min(max(0.06 * chars, 0.7), 2.2, seconds * 0.45)
    step = typing / len(stages)
    parts = [(p, step) for p in stages] + [(final, seconds - typing + 0.5)]
    try:
        cmd, graph = ["ffmpeg", "-y"], ""
        for k, (png, d) in enumerate(parts):
            cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", str(png)]
            graph += f"[{k}:v]{NORM}[v{k}];"
        graph += "".join(f"[v{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0[c];[c]format=yuv420p[v]"
        run(cmd + ["-filter_complex", graph, "-map", "[v]", "-frames:v", str(n)] + ENC + [str(out)])
    except RuntimeError as e:
        print(f"Typing animation failed, using still: {str(e)[-300:]}")
        _still(final, seconds, out)


def _build_step(frame, seconds, out):
    """frame = (full, zoom) | {"kind": "flow", ...} | {"kind": "type", ...}"""
    if isinstance(frame, dict) and frame.get("kind") == "flow":
        return _flow_clip(frame["png"], frame["coords"], seconds, out)
    if isinstance(frame, dict) and frame.get("kind") == "type":
        return _type_clip(frame["stages"], frame["final"], frame["chars"], seconds, out)
    full, zoom = frame
    return _step_clip(full, zoom, seconds, out)


def _outro_clip(bg, bg_alt, kid, seconds, out):
    """Subscribe ending: button pulses + bell rings (two backgrounds swapped every 0.5 s),
    the child pops up from below with a small bounce, then gently floats."""
    n = round(seconds * FPS)
    loop = ["-loop", "1", "-framerate", str(FPS), "-t", f"{seconds + 0.5:.3f}"]
    pulse = f"[0:v]{NORM}[a];[1:v]{NORM}[b];[a][b]overlay=0:0:enable='gte(mod(t,1),0.5)'[bg]"
    y_anim = (f"if(lt(t,0.7),{KID_Y}+700*pow(1-t/0.7,2)-50*sin(PI*t/0.7),"
              f"{KID_Y}+10*sin(2*PI*(t-0.7)/1.6))")
    tries = []
    if kid:
        tries.append((f"{pulse};[2:v]format=rgba[k];[bg][k]overlay=x={KID_X}:y='{y_anim}'[o];[o]format=yuv420p[v]", True))
        tries.append((f"{pulse};[2:v]format=rgba[k];[bg][k]overlay=x={KID_X}:y={KID_Y}[o];[o]format=yuv420p[v]", True))
    tries.append((f"{pulse};[bg]format=yuv420p[v]", False))
    for graph, with_kid in tries:
        try:
            inputs = loop + ["-i", str(bg)] + loop + ["-i", str(bg_alt)]
            if with_kid:
                inputs += loop + ["-i", str(kid)]
            run(["ffmpeg", "-y"] + inputs + ["-filter_complex", graph, "-map", "[v]",
                                             "-frames:v", str(n)] + ENC + [str(out)])
            return
        except RuntimeError as e:
            print(f"Outro animation step failed, trying simpler: {str(e)[-300:]}")
    _still(bg, seconds, out)


def make_video(title_png, frames, end_png, voices, segments, workdir, hook=None, hook_text="",
               outro=None):
    """Returns (final_path, chapters) where chapters = [(start_seconds, heading)].
    hook = (wav, seconds): spoken over the title screen, so the video starts talking at once.
    outro = (bg, bg_alt, kid_png_or_None, wav, seconds, text): the subscribe ending."""
    workdir.mkdir(parents=True, exist_ok=True)
    clips, audio, events, chapters = [], [], [], [(0.0, "Introduction")]
    k, t = 0, 0.0

    def add_piece(builder, png_args, wav, seconds, text):
        """One clip + its audio, both exactly the same (frame-snapped) length -> no drift."""
        nonlocal k, t, events
        secs = _snap(seconds)
        clip = workdir / f"clip_{k:04d}.mp4"
        builder(*png_args, secs, clip)
        if wav is None:
            piece_wav = silence(secs, workdir / f"aud_{k:04d}.wav")
        else:
            piece_wav = _fit_audio(wav, secs, workdir / f"aud_{k:04d}.wav")
        clips.append(clip)
        audio.append(piece_wav)
        if text:
            events += _subs(text, t, secs)
        t += secs
        k += 1

    if hook:
        hook_wav, hook_secs = hook
        add_piece(_still, (title_png,), hook_wav, hook_secs, hook_text)
    else:
        add_piece(_still, (title_png,), None, TITLE_SECONDS, "")
    for seg, seg_frames, seg_voices in zip(segments, frames, voices):
        chapters.append((t, seg["slide_heading"]))
        for step, frame, (wav, secs) in zip(seg["steps"], seg_frames, seg_voices):
            add_piece(_build_step, (frame,), wav, secs, step["say"])
    if outro:
        bg, bg_alt, kid, o_wav, o_secs, o_text = outro
        add_piece(_outro_clip, (bg, bg_alt, kid), o_wav, o_secs + 1.2, o_text)
    else:
        add_piece(_still, (end_png,), None, END_SECONDS, "")

    missing = [p for p in clips + audio if not p.exists()]
    if missing:
        raise RuntimeError(f"Missing media before joining: {[str(p) for p in missing[:5]]}")
    (workdir / "clips.txt").write_text("".join(_list_line(c) for c in clips), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "clips.txt", "-c", "copy", "video.mp4"],
        cwd=workdir, timeout=600)
    (workdir / "audio.txt").write_text("".join(_list_line(a) for a in audio), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "audio.txt", "-c", "copy", "audio.wav"], cwd=workdir)
    (workdir / "subs.ass").write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")

    run(["ffmpeg", "-y", "-i", "video.mp4", "-i", "audio.wav", "-vf", "ass=subs.ass",
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "22", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
         "-movflags", "+faststart", "final.mp4"], cwd=workdir, timeout=1200)   # full-video encode
    final = workdir / "final.mp4"
    print(f"Video ready: {duration(final) / 60:.1f} min, {len(clips)} clips")
    return final, chapters
