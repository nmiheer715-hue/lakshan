"""Record a real sample patient with Sarvam, for judges who run Lakshan without a key.

Run once (needs SARVAM_API_KEY in .env):   python -m tools.make_sample_patient

It speaks each Lakshan question in Bengali, speaks the patient's answer in a
second voice, then runs every answer back through Sarvam speech-to-text (and
audio-to-English) exactly as the kiosk does. The kiosk's "Play sample patient"
button replays the result: real Sarvam audio and real transcripts, no key needed.
"""

import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.server import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from app import flow, sarvam, script, triage  # noqa: E402

LANG = "bn-IN"
OUT = ROOT / "app" / "static" / "sample"
LAKSHAN_VOICE, PATIENT_VOICE = "shubh", "ritu"

# An invented patient (not a real person): a 32-year-old woman with fever.
ANSWERS = {
    "consent": "হ্যাঁ",
    "complaint": "চার দিন ধরে জ্বর, গা হাত পা ব্যথা",
    "name": "আমার নাম মালতী সরকার",
    "phone": "না",
    "gender": "মহিলা",
    "age": "বত্রিশ",
    "fever_rash": "না",
    "fever_chills": "হ্যাঁ, রাতে খুব কাঁপুনি দেয়",
    "danger_chest": "না",
    "danger_breath": "না",
    "danger_bleed": "না",
    "danger_faint": "না",
    "danger_preg": "না",
    "women_period": "দুই সপ্তাহ আগে",
    "since": "চার দিন",
    "severity": "ছয়",
    "meds": "প্যারাসিটামল খেয়েছি",
    # A lone "না" was heard as "নাও" ("now") in testing; real patients usually say more.
    "allergies": "না, কোনো অ্যালার্জি নেই",
}


def tts(text, speaker, name):
    import urllib.request  # noqa: F401  (sarvam uses it)
    payload = {"text": text, "language_code": LANG, "model": sarvam.TTS_MODEL, "speaker": speaker,
               "output_audio_codec": "mp3", "speech_sample_rate": 22050}
    data = sarvam._request("/text-to-speech", json.dumps(payload).encode(), "application/json")
    audio = base64.b64decode("".join(data["audios"]))
    (OUT / f"{name}.mp3").write_bytes(audio)
    return audio, f"/static/sample/{name}.mp3"


def main():
    if not sarvam.key_is_set():
        sys.exit("SARVAM_API_KEY is not set in .env")
    OUT.mkdir(parents=True, exist_ok=True)
    texts, _ = script.texts_for(LANG)
    answers, steps = {}, []
    while True:
        step_id, number, total = flow.next_step(answers)
        if not step_id:
            break
        spoken = ANSWERS[step_id]
        _, prompt_url = tts(texts[flow.text_key(step_id, answers, texts)], LAKSHAN_VOICE, f"q_{step_id}")
        audio, answer_url = tts(spoken, PATIENT_VOICE, f"a_{step_id}")
        # Same path as a live patient: transcribe, then English straight from the audio.
        native, _ = sarvam.speech_to_text(audio, "audio/mpeg", LANG, "transcribe")
        if step_id == "name":
            english, _ = sarvam.speech_to_text(audio, "audio/mpeg", LANG, "translit")
        elif step_id == "phone":
            english = native
        else:
            english, _ = sarvam.speech_to_text(audio, "audio/mpeg", LANG, "translate")
        english = triage.short_answer_english(native, english)  # same fix as the live kiosk
        answers[step_id] = {"native": native or spoken, "english": english or native or spoken}
        steps.append({"id": step_id, "prompt_audio": prompt_url, "answer_audio": answer_url, **answers[step_id]})
        print(f"{number:2d}/{total} {step_id:14s} {answers[step_id]['english']}")
    flags = triage.danger_flags(answers, script.STEPS)
    readback = sarvam.translate(triage.readback_english(answers, flags), "en-IN", LANG)
    _, readback_url = tts(readback + " " + texts["readback_ask"], LAKSHAN_VOICE, "q_readback")
    _, yes_url = tts("হ্যাঁ", PATIENT_VOICE, "a_readback")
    _, done_url = tts(texts["done"], LAKSHAN_VOICE, "q_done")
    sample = {
        "lang": LANG,
        "about": "Invented patient, recorded with Sarvam: questions and answers are real Sarvam audio, transcripts are real Sarvam speech-to-text.",
        "steps": steps,
        "readback": {"native": readback, "prompt_audio": readback_url, "answer_audio": yes_url},
        "done_audio": done_url,
    }
    (OUT / "sample.json").write_text(json.dumps(sample, ensure_ascii=False, indent=1), encoding="utf-8")
    size = sum(f.stat().st_size for f in OUT.iterdir())
    print(f"Saved {len(steps)} steps to {OUT} ({size // 1024} KB)")


if __name__ == "__main__":
    main()
