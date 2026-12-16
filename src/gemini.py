"""Gemini JSON calls with long retries, automatic backup model, and JSON repair."""
import json
import re
import time

from google import genai
from google.genai import types

from config import GEMINI_MODEL, env

WAITS = [20, 40, 60, 90, 120]          # seconds between attempts (6 attempts, ~5.5 min)
SKIP = ("tts", "image", "live", "audio", "embedding", "vision", "learnlm")
_backups = None


def _backup_models(client):
    """Other free Flash text models this key can use (detected, not hard-coded)."""
    global _backups
    if _backups is not None:
        return _backups
    names = []
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            actions = getattr(m, "supported_actions", None) or []
            low = name.lower()
            if actions and "generateContent" not in actions:
                continue
            if "flash" in low and not any(s in low for s in SKIP) and name != GEMINI_MODEL:
                names.append(name)
    except Exception as e:
        print(f"Could not list Gemini models: {e}")
    # stable models first, newest version first
    names.sort(key=lambda n: ("preview" in n or "exp" in n, [-ord(c) for c in n]))
    _backups = names[:3]
    print(f"Backup Gemini models: {_backups or 'none'}")
    return _backups


def _parse(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        cleaned = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        return json.loads(cleaned[start:end + 1])


def ask_json(prompt, temperature=0.7, retries=6):
    client = genai.Client(api_key=env("GEMINI_API_KEY", required=True))
    models, idx, last_error = [GEMINI_MODEL], 0, None
    busy_on_model = 0
    for attempt in range(retries):
        model = models[idx]
        try:
            resp = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature,
                    response_mime_type="application/json",
                    max_output_tokens=16384,
                ),
            )
            data = _parse(resp.text or "")
            if model != GEMINI_MODEL:
                print(f"(answered by backup model {model})")
            return data
        except json.JSONDecodeError as e:
            last_error = e
            print(f"Gemini attempt {attempt + 1} ({model}): broken JSON ({e}); retrying")
            time.sleep(5)
            continue
        except Exception as e:
            last_error = e
            msg = str(e)
            print(f"Gemini attempt {attempt + 1} ({model}) failed: {msg[:300]}")
            not_found = "404" in msg or "NOT_FOUND" in msg
            busy = any(k in msg for k in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "overloaded"))
            if len(models) == 1:
                models += _backup_models(client)
            if not_found or (busy and (busy_on_model := busy_on_model + 1) >= 2):
                if idx + 1 < len(models):
                    idx += 1
                    busy_on_model = 0
                    print(f"Switching to backup model: {models[idx]}")
                elif not_found:
                    raise RuntimeError(
                        f"Gemini model '{model}' not available and no backup model found. Set GitHub "
                        f"repo variable GEMINI_MODEL to a current model name. Details: {e}") from e
        if attempt < retries - 1:
            wait = WAITS[min(attempt, len(WAITS) - 1)]
            print(f"Waiting {wait}s before next attempt...")
            time.sleep(wait)
    raise RuntimeError(f"Gemini failed after {retries} tries: {last_error}")
