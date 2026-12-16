"""Settings. Secrets come ONLY from environment variables (GitHub Secrets)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
DATA = ROOT / "data"
SYLLABUS = DATA / "syllabus.json"
SYLLABUS_MD = DATA / "syllabus.md"
PROGRESS = DATA / "progress.json"

CHANNEL_NAME = "Azure Tamizha"


def env(name, default=None, required=False):
    value = os.environ.get(name) or default
    if required and not value:
        raise SystemExit(f"Missing environment variable / GitHub Secret: {name}")
    return value


GEMINI_MODEL = env("GEMINI_MODEL", "gemini-3.5-flash-lite")
TTS_VOICE = env("TTS_VOICE", "ta-IN-ValluvarNeural")   # male Tamil voice
TTS_RATE = env("TTS_RATE", "-5%")                       # a little slower, like a teacher
YT_PRIVACY = env("YT_PRIVACY", "public")
DRY_RUN = env("DRY_RUN", "0") == "1"

MIN_WORDS, MAX_WORDS = 450, 1100          # narration length per class
MIN_SECONDS, MAX_SECONDS = 180, 900       # final video 3-15 minutes
