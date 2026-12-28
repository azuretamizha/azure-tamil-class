"""Gemini JSON calls with time-based retries across all models, and JSON repair.

- 503 busy      -> move to the next model; waits grow 30s -> 60s -> 120s -> 180s.
- 429 quota     -> park that model for 10 min and move on immediately.
- 404 not found -> drop that model for the rest of the run.
Every model gets at least one try. Limits: 20 min per call, 35 min for the whole run."""
import json
import re
import time

from google import genai
from google.genai import types

from config import GEMINI_MODEL, env

WAITS = [30, 60, 120, 180]             # seconds between attempts once every model has been tried
SWITCH_WAIT = 5                        # short pause before trying a model not yet tried in this call
QUOTA_PARK = 600                       # a 429 model is skipped for 10 minutes
CALL_BUDGET = 20 * 60                  # max time one ask_json call keeps retrying
RUN_BUDGET = 35 * 60                   # max time all retries in one run may use (job limit is 90 min)
REQUEST_TIMEOUT_MS = 180_000           # one request may take at most 3 min; a stalled one counts as a failure
SKIP = ("tts", "image", "live", "audio", "embedding", "vision", "learnlm")
_backups = None
_RUN_START = time.monotonic()
_dropped = set()                       # 404 models: never retried in this run
_parked = {}                           # 429 models: model -> time it may be tried again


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


def _usable(models, now):
    return [m for m in models if m not in _dropped and _parked.get(m, 0) <= now]


def _next_model(models, current, now):
    """The next usable model after `current` in round-robin order (may be `current` itself)."""
    usable = _usable(models, now)
    if not usable:
        return None
    if current not in models:
        return usable[0]
    i = models.index(current)
    for m in models[i + 1:] + models[:i + 1]:
        if m in usable:
            return m
    return usable[0]


def ask_json(prompt, temperature=0.7, retries=None, budget=CALL_BUDGET):
    """retries=None: keep trying until the time budget ends. A number caps the attempts."""
    client = genai.Client(api_key=env("GEMINI_API_KEY", required=True),
                          http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
    deadline = min(time.monotonic() + budget, _RUN_START + RUN_BUDGET)
    models, last_error = [GEMINI_MODEL], None
    if GEMINI_MODEL in _dropped or GEMINI_MODEL in _parked:   # main model already failed earlier in this run
        models += [m for m in _backup_models(client) if m not in models]
    model = _next_model(models, None, time.monotonic()) or GEMINI_MODEL
    tried, busy_waits, attempt = set(), 0, 0
    while True:
        attempt += 1
        tried.add(model)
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
            print(f"Gemini attempt {attempt} ({model}): broken JSON ({e}); retrying")
        except Exception as e:
            last_error = e
            msg = str(e)
            print(f"Gemini attempt {attempt} ({model}) failed: {msg[:300]}")
            if len(models) == 1:
                models += [m for m in _backup_models(client) if m not in models]
            if "404" in msg or "NOT_FOUND" in msg:
                _dropped.add(model)
                print(f"{model} not available; dropped for this run")
                if not _usable(models, time.monotonic()) and not _parked:
                    raise RuntimeError(
                        f"Gemini model '{model}' not available and no backup model found. Set GitHub "
                        f"repo variable GEMINI_MODEL to a current model name. Details: {e}") from e
            elif "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                _parked[model] = time.monotonic() + QUOTA_PARK
                print(f"{model} is out of quota; skipping it for {QUOTA_PARK // 60} min")

        now = time.monotonic()
        nxt = _next_model(models, model, now)
        if nxt is None:                                    # every model parked: wait for the first to return
            parked_here = [m for m in models if m in _parked and m not in _dropped]
            if not parked_here:
                break
            nxt = min(parked_here, key=lambda m: _parked[m])
            wait = max(1, int(_parked[nxt] - now))
        elif nxt not in tried:                             # a model not yet tried in this call: go quickly
            wait = SWITCH_WAIT
        else:
            wait = WAITS[min(busy_waits, len(WAITS) - 1)]
            busy_waits += 1
        untried_left = any(m not in tried for m in _usable(models, now))
        if retries is not None and attempt >= retries:
            break
        if now + wait > deadline and not (untried_left and wait == SWITCH_WAIT):
            break
        if nxt != model:
            print(f"Switching to model: {nxt}")
        print(f"Waiting {wait}s before next attempt...")
        time.sleep(wait)
        model = nxt
    used = int(time.monotonic() - _RUN_START) // 60
    raise RuntimeError(f"Gemini failed after {attempt} tries on {sorted(tried)} "
                       f"(run has used {used} min of retries): {last_error}")
