"""TEST ONLY: same Tamil paragraph with edge-tts and Gemini TTS voices, to compare by ear."""
import traceback

import tts
from config import OUT

SAMPLE = ("வணக்கம் students... இன்னைக்கு நாம ஒரு சின்ன விஷயம் பார்க்கப் போறோம். "
          "நீங்க ஒரு வீடு வாடகைக்கு எடுக்குறீங்கன்னு வச்சுக்கோங்க... சொந்தமா வீடு கட்டணும்னா "
          "நிறைய பணம், நிறைய நேரம் தேவை. ஆனா வாடகை வீடுன்னா, தேவைப்படும்போது மட்டும் பணம் கட்டுறோம். "
          "Cloud Computing-உம் அப்படித்தான்... Server-ஐ நாம வாங்க வேண்டாம். Microsoft Azure மாதிரி "
          "company-கிட்ட இருந்து வாடகைக்கு எடுத்துக்கலாம். சரியா? புரியுதா?")

MALE_VOICES = ["Charon", "Orus", "Fenrir"]


def main():
    out = OUT / "tts_test"
    out.mkdir(parents=True, exist_ok=True)
    results = []

    try:
        tts.edge(SAMPLE, out / "1_edge_Valluvar_male.mp3")
        results.append("OK   1_edge_Valluvar_male.mp3")
    except Exception as e:
        results.append(f"FAIL edge-tts: {e}")

    try:
        models = tts.gemini_tts_models()
        print("Gemini TTS models available:", models or "NONE")
    except Exception as e:
        models = []
        print("Could not list Gemini models:", e)
    if not models:
        results.append("FAIL Gemini TTS: no TTS model available for this API key / free tier")
    else:
        model = models[0]
        for n, voice in enumerate(MALE_VOICES, 2):
            name = f"{n}_gemini_{voice}_male.wav"
            try:
                tts.gemini(SAMPLE, out / name, voice=voice, model=model)
                results.append(f"OK   {name}  (model {model})")
            except Exception as e:
                traceback.print_exc()
                results.append(f"FAIL {name}: {e}")

    report = "\n".join(results)
    (out / "RESULTS.txt").write_text(report + "\n", encoding="utf-8")
    print("\n===== TTS TEST RESULTS =====\n" + report)


if __name__ == "__main__":
    main()
