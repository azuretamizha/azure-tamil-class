"""Male Tamil voice, one audio file per slide."""
import asyncio

import edge_tts
from gtts import gTTS

from config import TTS_RATE, TTS_VOICE
from utils import duration, run

PAUSE = 0.6  # seconds of silence after each slide, like a teacher pausing


async def _edge(text, path):
    await edge_tts.Communicate(text, TTS_VOICE, rate=TTS_RATE).save(str(path))


def _synth(text, mp3):
    for attempt in range(3):
        try:
            asyncio.run(_edge(text, mp3))
            if mp3.exists() and mp3.stat().st_size > 0:
                return
        except Exception as e:
            print(f"edge-tts attempt {attempt + 1} failed: {e}")
    print("edge-tts failed; using gTTS backup (female voice)")
    gTTS(text=text, lang="ta").save(str(mp3))


def silence(seconds, wav):
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(seconds), str(wav)])
    return wav


def narrate(segments, workdir):
    """Returns list of (wav_path, seconds), one per segment."""
    workdir.mkdir(parents=True, exist_ok=True)
    out = []
    for i, seg in enumerate(segments, 1):
        mp3, wav = workdir / f"voice_{i:03d}.mp3", workdir / f"voice_{i:03d}.wav"
        _synth(seg["narration"], mp3)
        run(["ffmpeg", "-y", "-i", str(mp3), "-af", f"apad=pad_dur={PAUSE}",
             "-ar", "44100", "-ac", "1", str(wav)])
        out.append((wav, duration(wav)))
    return out
