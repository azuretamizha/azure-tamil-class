import json
import time

from google import genai
from google.genai import types

from config import GEMINI_MODEL, env


def ask_json(prompt, temperature=0.7, retries=4):
    client = genai.Client(api_key=env("GEMINI_API_KEY", required=True))
    last_error = None
    for attempt in range(retries):
        try:
            resp = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=temperature,
                    response_mime_type="application/json",
                ),
            )
            return json.loads(resp.text)
        except Exception as e:
            last_error = e
            print(f"Gemini attempt {attempt + 1} failed: {e}")
            if "404" in str(e) or "NOT_FOUND" in str(e):
                raise RuntimeError(
                    f"Gemini model '{GEMINI_MODEL}' not available. Set GitHub repo variable "
                    f"GEMINI_MODEL to a current model name. Details: {e}") from e
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"Gemini failed after {retries} tries: {last_error}")
