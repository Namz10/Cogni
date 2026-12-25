"""Spike 2: saaras:v4 codemix, language "unknown", keyterms, and accepted audio formats.

Input is the synthetic speech written by spike_tts.py, plus optional browser recordings
(scratch/browser_*.webm|mp4|wav) made with scripts/audio_spike.html.
"""

import re
import wave
from concurrent.futures import ThreadPoolExecutor

from _common import SCRATCH, attempt, client, save

KEYTERMS = ["Marcus Aurelius", "ungrateful", "arrogant", "cooperation"]
MIME = {"wav": "audio/wav", "mp3": "audio/mpeg", "aac": "audio/aac", "webm": "audio/webm", "mp4": "audio/mp4"}


def main() -> None:
    c = client()

    def stt(name: str, **kw) -> dict:
        path = SCRATCH / name
        if not path.exists():
            return {"error": f"missing {name}: run spike_tts.py first"}
        r, ms, err = attempt(lambda: c.speech_to_text.transcribe(
            file=(name, path.read_bytes(), MIME[path.suffix[1:]]), model="saaras:v4", mode="codemix", **kw))
        if err:
            return {"ms": ms, "error": err}
        return {"ms": ms, "language_code": r.language_code, "language_probability": r.language_probability, "transcript": r.transcript}

    jobs = {
        "codemix_unknown": ("codemix_v4.wav", {"language_code": "unknown"}),
        "codemix_unknown_keyterms": ("codemix_v4.wav", {"language_code": "unknown", "keyterms": KEYTERMS}),
        "codemix_hi_keyterms": ("codemix_v4.wav", {"language_code": "hi-IN", "keyterms": KEYTERMS}),
        "english_unknown": ("en_v4.wav", {"language_code": "unknown"}),
        "format_mp3": ("codemix_v4.mp3", {"language_code": "unknown"}),
        "format_aac": ("codemix_v4.aac", {"language_code": "unknown"}),
        # Did bulbul:v4-flash really speak Malayalam and Odia? Transcribe it back.
        "ml_v4_roundtrip": ("ml_v4_default.wav", {"language_code": "unknown"}),
        "od_v4_roundtrip": ("od_v4_default.wav", {"language_code": "unknown"}),
        "ml_v3_roundtrip": ("ml_v3.wav", {"language_code": "unknown"}),
        "od_v3_roundtrip": ("od_v3.wav", {"language_code": "unknown"}),
    }
    for f in sorted(SCRATCH.glob("browser_*")):
        jobs[f.stem + "_" + f.suffix[1:]] = (f.name, {"language_code": "unknown"})
    with ThreadPoolExecutor(5) as pool:
        results = dict(zip(jobs, pool.map(lambda j: stt(j[0], **j[1]), jobs.values())))

    with wave.open(str(SCRATCH / "codemix_v4.wav")) as w:
        fmt = {"rate": w.getframerate(), "channels": w.getnchannels(), "seconds": round(w.getnframes() / w.getframerate(), 2)}
    text = results["codemix_unknown"].get("transcript", "")
    save("stt", {
        "all_calls_ok": all("error" not in r for r in results.values()),
        "mixed_script_output": bool(re.search(r"[\u0900-\u097F]", text)) and bool(re.search(r"[A-Za-z]{3}", text)),
        "unknown_detects_hindi": results["codemix_unknown"].get("language_code") == "hi-IN",
    }, {"source": "synthetic bulbul speech, not a real recording", "wav": fmt, "results": results,
        "est_inr": round(fmt["seconds"] * 5 * 0.49 / 60 + 0.05, 3)})


if __name__ == "__main__":
    main()
