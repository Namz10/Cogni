"""Spike 6: bulbul:v4-flash speakers, ml-IN/od-IN on v4 vs v3, and audio for the STT spike.

Writes synthetic speech to scratch/ (gitignored). Synthetic speech is easier than a real phone
recording, so STT results based on it are an upper bound, never an accuracy claim.
"""

import base64

from _common import SCRATCH, attempt, client, save

CODEMIX = ("Marcus Aurelius कहता है कि सुबह उठते ही खुद को बोलो, आज मुझे ungrateful और arrogant लोग मिलेंगे। "
           "लेकिन वो मुझे hurt नहीं कर सकते, क्योंकि हम cooperation के लिए बने हैं।")
CASES = [
    ("en_v4", "Begin the morning by saying to yourself: I shall meet with the busybody, the ungrateful, the arrogant.", "en-IN", "bulbul:v4-flash", "simran_en_conversation"),
    ("codemix_v4", CODEMIX, "hi-IN", "bulbul:v4-flash", "ishita_enhi_companion"),
    ("ml_v4_default", "നിങ്ങൾ ഇന്ന് എന്താണ് വായിച്ചത്?", "ml-IN", "bulbul:v4-flash", None),
    ("od_v4_default", "ଆପଣ ଆଜି କଣ ପଢ଼ିଲେ?", "od-IN", "bulbul:v4-flash", None),
    ("ml_v3", "നിങ്ങൾ ഇന്ന് എന്താണ് വായിച്ചത്?", "ml-IN", "bulbul:v3", "ishita"),
    ("od_v3", "ଆପଣ ଆଜି କଣ ପଢ଼ିଲେ?", "od-IN", "bulbul:v3", "ishita"),
    ("v3_name_on_v4", "Hello.", "en-IN", "bulbul:v4-flash", "ishita"),
]


def main() -> None:
    c = client()
    SCRATCH.mkdir(exist_ok=True)
    results, inr = {}, 0.0
    for name, text, lang, model, speaker in CASES:
        extra = {"speaker": speaker} if speaker else {}
        r, ms, err = attempt(lambda: c.text_to_speech.convert(
            text=text, language_code=lang, model=model, speech_sample_rate=16000, output_audio_codec="wav", **extra))
        if err:
            results[name] = {"model": model, "speaker": speaker, "ms": ms, "error": err}
            continue
        audio = base64.b64decode("".join(r.audios))
        (SCRATCH / f"{name}.wav").write_bytes(audio)
        results[name] = {"model": model, "speaker": speaker, "ms": ms, "bytes": len(audio), "chars": len(text)}
        inr += len(text) * (3 if model.endswith("v3") else 2) / 1000
    for codec in ("mp3", "opus", "aac"):
        r, ms, err = attempt(lambda: c.text_to_speech.convert(
            text=CODEMIX, language_code="hi-IN", model="bulbul:v4-flash", speaker="ishita_enhi_companion", output_audio_codec=codec))
        if not err:
            (SCRATCH / f"codemix_v4.{codec}").write_bytes(base64.b64decode("".join(r.audios)))
            inr += len(CODEMIX) * 2 / 1000
        results[f"codec_{codec}"] = {"ms": ms, "error": err}
    save("tts", {k: "error" not in results[k] for k in ("en_v4", "codemix_v4", "ml_v3", "od_v3")},
         {"results": results, "est_inr": round(inr, 4)})


if __name__ == "__main__":
    main()
