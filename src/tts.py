"""Tamil voice for every spoken step. Engine: edge (edge-tts) or gemini (Gemini TTS).
Fallback order: chosen engine -> edge-tts male -> gTTS (last resort)."""
import asyncio
import json
import re
import time
import wave
from pathlib import Path

import edge_tts
from gtts import gTTS

from config import (GEMINI_TTS_MODEL, GEMINI_TTS_VOICE, KID_PITCH, KID_RATE, KID_VOICE,
                    TTS_ENGINE, TTS_RATE, TTS_STYLE, TTS_VOICE, env)
from utils import duration, run

PAUSE = 0.35  # silence after each step, like a teacher breathing between sentences
EDGE_TIMEOUT = 60           # seconds per voice step; a stalled connection is retried, never waited on forever
_tts_model = None

# ---------- spoken-only respelling (data/pronunciation.json) ----------
PRON_FILE = Path(__file__).resolve().parent.parent / "data" / "pronunciation.json"


def _load_pron():
    try:
        terms = json.loads(PRON_FILE.read_text(encoding="utf-8")).get("terms", {})
    except (OSError, ValueError) as e:
        print(f"Pronunciation list not loaded ({e}); terms are spoken as written")
        return None
    if not terms:
        return None
    alt = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))   # longest first
    lookup = {t.lower(): v for t, v in terms.items()}
    # optional plain "s" plural: Server -> Servers (spoken with a trailing ஸ்)
    return lookup, re.compile(rf"(?<![A-Za-z0-9])({alt})(s?)(?![A-Za-z0-9])", re.I)


PRON = _load_pron()
_respelled = set()
_unmapped = set()           # English words the voice had to read itself (candidates for pronunciation.json)
_EN_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]+")


def _spoken(text):
    """Text for the voice only: English terms become their Tamil-letter respelling."""
    if PRON is None or not text:
        return text
    lookup, rx = PRON

    def repl(m):
        _respelled.add(m.group(1) + m.group(2))
        return lookup[m.group(1).lower()] + ("ஸ்" if m.group(2) else "")
    out = rx.sub(repl, text)
    _unmapped.update(w.lower() for w in _EN_WORD.findall(out))
    return out


# ---------- edge-tts ----------
async def _edge_async(text, path, voice, rate, pitch):
    await asyncio.wait_for(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(str(path)),
                           timeout=EDGE_TIMEOUT)


def edge(text, path, voice=TTS_VOICE, rate=TTS_RATE, pitch="+0Hz"):
    for attempt in range(3):
        try:
            asyncio.run(_edge_async(text, path, voice, rate, pitch))
            if path.exists() and path.stat().st_size > 0:
                return path
        except Exception as e:
            why = f"timed out after {EDGE_TIMEOUT}s" if isinstance(e, asyncio.TimeoutError) else e
            print(f"edge-tts attempt {attempt + 1} failed: {why}")
            time.sleep(3)
    raise RuntimeError("edge-tts failed")


# ---------- Gemini TTS ----------
def gemini_tts_models():
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=env("GEMINI_API_KEY", required=True),
                          http_options=types.HttpOptions(timeout=180_000))
    return [m.name.replace("models/", "") for m in client.models.list() if "tts" in m.name.lower()]


def gemini(text, path, voice=GEMINI_TTS_VOICE, model=None, style=TTS_STYLE):
    """Writes a 24 kHz mono WAV. Raises on failure."""
    global _tts_model
    from google import genai
    from google.genai import types
    if model is None:
        if _tts_model is None:
            _tts_model = GEMINI_TTS_MODEL or (gemini_tts_models() or [None])[0]
            if not _tts_model:
                raise RuntimeError("No Gemini TTS model available for this key")
            print(f"Gemini TTS model: {_tts_model}")
        model = _tts_model
    client = genai.Client(api_key=env("GEMINI_API_KEY", required=True),
                          http_options=types.HttpOptions(timeout=180_000))
    last = None
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=model, contents=style + text,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
            pcm = resp.candidates[0].content.parts[0].inline_data.data
            with wave.open(str(path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(pcm)
            return path
        except Exception as e:
            last = e
            wait = 40 if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) else 8
            print(f"Gemini TTS attempt {attempt + 1} failed: {e} (waiting {wait}s)")
            time.sleep(wait)
    raise RuntimeError(f"Gemini TTS failed: {last}")


# ---------- pipeline ----------
def _synth(text, raw_base):
    text = _spoken(text)
    if TTS_ENGINE == "gemini":
        try:
            return gemini(text, raw_base.with_suffix(".gem.wav"))
        except Exception as e:
            print(f"Gemini TTS unavailable ({e}); using edge-tts male voice")
    try:
        return edge(text, raw_base.with_suffix(".mp3"))
    except Exception as e:
        print(f"edge-tts failed ({e}); using gTTS backup (female voice)")
        p = raw_base.with_suffix(".gtts.mp3")
        gTTS(text=text, lang="ta", timeout=60).save(str(p))
        return p


def silence(seconds, wav):
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(seconds), str(wav)])
    return wav


def narrate_hook(text, workdir):
    """Voice for the opening hook (spoken over the title screen). Returns (wav, seconds) or None."""
    if not text:
        return None
    workdir.mkdir(parents=True, exist_ok=True)
    raw = _synth(text, workdir / "hook")
    wav = workdir / "hook.wav"
    run(["ffmpeg", "-y", "-i", str(raw), "-af", f"apad=pad_dur={PAUSE}", "-ar", "44100", "-ac", "1", str(wav)])
    return wav, duration(wav)


def narrate(segments, workdir):
    """Returns voices[seg][step] = (wav_path, seconds)."""
    workdir.mkdir(parents=True, exist_ok=True)
    voices = []
    for i, seg in enumerate(segments, 1):
        seg_voices = []
        for j, step in enumerate(seg["steps"], 1):
            wav = workdir / f"v{i:03d}_{j:02d}.wav"
            if step.get("silent"):                  # quiz countdown: thinking time, no voice
                silence(step["silent"], wav)
                seg_voices.append((wav, float(step["silent"])))
                continue
            raw = _synth(step["say"], workdir / f"v{i:03d}_{j:02d}")
            run(["ffmpeg", "-y", "-i", str(raw), "-af", f"apad=pad_dur={PAUSE}",
                 "-ar", "44100", "-ac", "1", str(wav)])
            seg_voices.append((wav, duration(wav)))
        voices.append(seg_voices)
    if _respelled:
        print(f"Voice respelled terms (pronunciation.json): {sorted(_respelled, key=str.lower)}")
    if _unmapped:
        print(f"English words spoken without a respelling ({len(_unmapped)}), check by ear and add to "
              f"pronunciation.json if needed: {sorted(_unmapped)[:80]}")
    return voices


def narrate_outro(text, workdir):
    """Child-like voice for the subscribe ending. Falls back to the normal voice. Returns (wav, seconds)."""
    workdir.mkdir(parents=True, exist_ok=True)
    try:
        raw = edge(_spoken(text), workdir / "outro_kid.mp3", voice=KID_VOICE, rate=KID_RATE, pitch=KID_PITCH)
    except Exception as e:
        print(f"Child voice failed ({e}); using the normal voice for the ending")
        raw = _synth(text, workdir / "outro")
    wav = workdir / "outro.wav"
    run(["ffmpeg", "-y", "-i", str(raw), "-af", f"apad=pad_dur={PAUSE}", "-ar", "44100", "-ac", "1", str(wav)])
    return wav, duration(wav)
