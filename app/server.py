"""Lakshan web server: patient kiosk, doctor view and a small JSON API.

Standard library only. Run with:  python -m app.server
Without SARVAM_API_KEY the app still starts: the doctor view shows sample
patients and the kiosk shows "Sarvam key not set" and accepts typed answers.
"""

import json
import re
import mimetypes
import os
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import auth, checks, flow, sarvam, script, triage

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA_FILE = Path(os.environ.get("LAKSHAN_DATA", ROOT.parent / "data" / "intakes.json"))
MAX_AUDIO_BYTES = 8 * 1024 * 1024


def load_dotenv(path):
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"'))


class Store:
    """Intakes kept in memory and saved to a JSON file."""

    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.items = []
        if path.exists():
            try:
                self.items = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self.items = []
        if not self.items:
            self.seed_samples()

    def seed_samples(self):
        samples = json.loads((ROOT / "samples.json").read_text(encoding="utf-8"))
        for i, s in enumerate(samples):
            created = time.time() - s.get("days_ago", 0) * 86400 - 600 + i * 60
            item = self.add(s["token"], s["lang"], s["answers"], [], demo=True, created=created)
            if s.get("plan"):  # pre-translated plans let the full loop play without a key
                self.update(item["id"], plan={**s["plan"], "confirmed": s.get("days_ago", 0) > 0})
            if s.get("days_ago"):
                self.update(item["id"], seen=True)

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def add(self, token, lang, answers, corrections, demo=False, created=None):
        flags = triage.danger_flags(answers, script.STEPS)
        item = {
            "id": uuid.uuid4().hex[:10],
            "token": token,
            "lang": lang,
            "created": created or time.time(),
            "answers": answers,
            "patient": triage.patient_info(answers),
            "corrections": corrections,
            "flags": flags,
            "summary": triage.summary_lines(answers, flags, script.STEPS),
            "plan": None,
            "seen": False,
            "demo": demo,
        }
        with self.lock:
            # Two kiosks can show the same next number; the first to save keeps it.
            if not token or any(i["token"] == token for i in self.items if not i.get("demo")):
                item["token"] = self._next_token_locked()
            self.items.append(item)
            self.save()
        return item

    def get(self, item_id):
        return next((i for i in self.items if i["id"] == item_id), None)

    def update(self, item_id, **fields):
        with self.lock:
            item = self.get(item_id)
            if item:
                item.update(fields)
                self.save()
            return item

    def backfill_english(self, item):
        """Translate an older record saved before typed answers were translated (once, then saved)."""
        answers = json.loads(json.dumps(item["answers"]))  # work on a copy outside the lock
        if not english_answers(answers, item["lang"]):
            return
        flags = triage.danger_flags(answers, script.STEPS)
        self.update(item["id"], answers=answers, flags=flags,
                    summary=triage.summary_lines(answers, flags, script.STEPS))

    def queue(self):
        for item in list(self.items):
            if any(isinstance(a, dict) and k not in SKIP_TRANSLATION and needs_english(a)
                   for k, a in item["answers"].items()):
                self.backfill_english(item)

        def rank(item):
            statuses = {f["status"] for f in item["flags"]}
            if "confirmed" in statuses:
                level = 0
            elif statuses:
                level = 1
            else:
                level = 2
            return (item["seen"], level, item["created"])

        today = time.time() - 18 * 3600  # older visits only appear as history, not in the queue
        current = [i for i in self.items if i["created"] >= today]
        return [self.with_history(i) for i in sorted(current, key=rank)]

    def with_history(self, item):
        """A copy of the intake plus earlier visits by the same phone number."""
        phone = (item.get("patient") or {}).get("phone")
        past = []
        if phone:
            past = sorted(
                (i for i in self.items
                 if i["id"] != item["id"] and i["created"] < item["created"]
                 and (i.get("patient") or {}).get("phone") == phone),
                key=lambda i: i["created"], reverse=True,
            )
        history = [{
            "created": p["created"],
            "token": p["token"],
            "complaint": p["summary"][0]["text"],
            "danger": p["summary"][4]["text"],
            "plan": (p.get("plan") or {}).get("english", ""),
        } for p in past]
        # Recomputed so older records also show the name in English letters.
        return {**item, "patient": triage.patient_info(item["answers"]), "history": history, "visit": len(history) + 1}

    def next_token(self):
        with self.lock:
            return self._next_token_locked()

    def _next_token_locked(self):
        numbers = [int(m.group(1)) for i in self.items if (m := re.fullmatch(r"A-(\d+)", i.get("token", "")))]
        return f"A-{max(numbers, default=13) + 1:03d}"


load_dotenv(ROOT.parent / ".env")
STORE = Store(DATA_FILE)
DEMO_LOGINS_CREATED = auth.ensure_demo_doctors()


# Every patient hears the same questions, so their audio is made by Sarvam once
# and reused. Only the kiosk's fixed wording is kept: read-backs and plans hold a
# patient's details and are always spoken fresh. Kept in memory, so a restart clears it.
TTS_CACHE = {}
TTS_CACHE_MAX = 600
_tts_lock = threading.Lock()


def speak(text, lang):
    """Returns (base64 audio, came_from_cache)."""
    fixed = script.is_fixed_prompt(text, lang)
    key = (lang, sarvam.TTS_MODEL, sarvam.TTS_SPEAKER, text)
    if fixed:
        with _tts_lock:
            audio = TTS_CACHE.get(key)
        if audio:
            return audio, True
    audio = sarvam.text_to_speech(text, lang)
    if fixed:
        with _tts_lock:
            if len(TTS_CACHE) >= TTS_CACHE_MAX:
                TTS_CACHE.pop(next(iter(TTS_CACHE)))  # drop the oldest entry
            TTS_CACHE[key] = audio
    return audio, False


SKIP_TRANSLATION = {"name", "phone"}  # names are transliterated, phone numbers are digits


def needs_english(answer):
    native = (answer.get("native") or "").strip()
    english = (answer.get("english") or "").strip()
    return bool(native) and not native.isascii() and (not english or english == native or not english.isascii())


def english_answers(answers, lang):
    """Give every answer an English version for the doctor.

    Spoken answers already have English straight from the audio. Typed answers and
    browser-speech answers arrive in the patient's script only, so they are
    translated here as text. Returns True if anything changed.
    """
    if not sarvam.key_is_set() or lang.startswith("en"):
        return False
    changed = False
    for step_id, answer in answers.items():
        if step_id in SKIP_TRANSLATION or not isinstance(answer, dict) or not needs_english(answer):
            continue
        try:
            english = sarvam.translate(answer["native"], lang, "en-IN")
            answer["english"] = triage.short_answer_english(answer["native"], english)
            changed = True
        except sarvam.SarvamError:
            break  # leave the rest in the patient's script; the doctor still sees the original
    return changed


def english_name(answers, lang):
    """Put the patient's name in English letters for the doctor.

    Sarvam transliteration when the key is set; otherwise triage.patient_info
    falls back to the offline romaniser in romanize.py.
    """
    name = answers.get("name")
    if not name or not sarvam.key_is_set():
        return
    english = (name.get("english") or "").strip()
    native = (name.get("native") or "").strip()
    if (english and english.isascii()) or not native or native.isascii():
        return
    try:
        roman = sarvam.transliterate(triage.clean_name(native), lang, "en-IN")
    except sarvam.SarvamError:
        return
    if roman and roman.isascii():
        name["english"] = roman


class Handler(BaseHTTPRequestHandler):
    server_version = "Lakshan/1.0"

    # ---- helpers -------------------------------------------------------
    def send_json(self, data, status=200, headers=None):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, location):
        self.send_response(302)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def doctor(self):
        """The logged-in doctor for this request, or None."""
        return auth.user_for(auth.token_from_cookie(self.headers.get("Cookie")))

    def send_error_json(self, message, status=400):
        self.send_json({"error": message}, status)

    def read_body(self, limit=MAX_AUDIO_BYTES):
        length = int(self.headers.get("Content-Length") or 0)
        if length > limit:
            raise ValueError("Request too large")
        return self.rfile.read(length) if length else b""

    def read_json(self):
        raw = self.read_body(limit=256 * 1024)
        return json.loads(raw.decode("utf-8")) if raw else {}

    def send_static(self, rel):
        path = (STATIC / rel).resolve()
        if STATIC not in path.parents or not path.is_file():
            self.send_error_json("Not found", 404)
            return
        body = path.read_bytes()
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):  # keep logs short; never log bodies
        print(f"[{self.log_date_time_string()}] {self.command} {self.path.split('?')[0]} {args[1] if len(args) > 1 else ''}")

    # ---- routes --------------------------------------------------------
    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path in ("/", "/kiosk"):
            return self.send_static("index.html")
        if url.path == "/login":
            return self.send_static("login.html")
        if url.path == "/doctor":
            if not self.doctor():
                return self.redirect("/login")
            return self.send_static("doctor.html")
        if url.path == "/api/demo-accounts":
            return self.send_json({"accounts": auth.demo_accounts()})
        if url.path == "/api/me":
            doctor = self.doctor()
            return self.send_json(doctor) if doctor else self.send_error_json("Not logged in", 401)
        if url.path.startswith("/static/"):
            return self.send_static(url.path[len("/static/"):])
        if url.path == "/api/config":
            return self.send_json({
                "key_set": sarvam.key_is_set(),
                "languages": script.LANGUAGES,
                "steps": script.STEPS,
                "next_token": STORE.next_token(),
            })
        if url.path == "/api/script":
            lang = q.get("lang", ["en-IN"])[0]
            if lang not in script.LANG_CODES:
                return self.send_error_json("Unknown language")
            texts, ok = script.texts_for(lang)
            return self.send_json({"lang": lang, "texts": texts, "translated": ok})
        if url.path == "/api/queue":
            doctor = self.doctor()
            if not doctor:
                return self.send_error_json("Not logged in", 401)
            return self.send_json({"items": STORE.queue(), "key_set": sarvam.key_is_set(), "me": doctor})
        self.send_error_json("Not found", 404)

    def do_POST(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        try:
            if url.path == "/api/stt":
                return self.handle_stt(q)
            if url.path == "/api/tts":
                data = self.read_json()
                audio, cached = speak(data.get("text", ""), data.get("lang", "en-IN"))
                return self.send_json({"audio": audio, "cached": cached})
            if url.path == "/api/check":
                data = self.read_json()
                hint = checks.check(data.get("step", ""), data.get("kind", ""), data.get("native", ""), data.get("english", ""))
                return self.send_json({"ok": hint is None, "hint": hint})
            if url.path == "/api/next":
                return self.handle_next(self.read_json())
            if url.path == "/api/readback":
                return self.handle_readback(self.read_json())
            if url.path == "/api/intake":
                return self.handle_intake(self.read_json())
            if url.path == "/api/login":
                return self.handle_login(self.read_json())
            if url.path == "/api/demo-login":
                token = auth.demo_login(self.read_json().get("username", ""))
                return self.send_json(auth.user_for(token), headers={"Set-Cookie": auth.session_cookie(token)})
            if url.path == "/api/logout":
                auth.logout(auth.token_from_cookie(self.headers.get("Cookie")))
                return self.send_json({"ok": True}, headers={"Set-Cookie": auth.session_cookie("", max_age=0)})
            if url.path.startswith("/api/intake/"):
                doctor = self.doctor()
                if not doctor:
                    return self.send_error_json("Not logged in", 401)
                return self.handle_intake_action(url.path.split("/")[3:], self.read_json(), doctor)
        except sarvam.SarvamError as e:
            status = 503 if "not set" in str(e) else 502
            return self.send_error_json(str(e), status)
        except (ValueError, json.JSONDecodeError) as e:
            return self.send_error_json(str(e))
        self.send_error_json("Not found", 404)

    def handle_stt(self, q):
        lang = q.get("lang", ["unknown"])[0]
        audio = self.read_body()
        if len(audio) < 1200:  # under ~0.1 s of compressed audio: treat as silence
            return self.send_json({"native": "", "english": "", "language": lang, "empty": True})
        audio_type = self.headers.get("Content-Type", "audio/webm")
        native, detected = sarvam.speech_to_text(audio, audio_type, lang, "transcribe")
        if not native:
            return self.send_json({"native": "", "english": "", "language": detected, "empty": True})
        mode = q.get("mode", [""])[0]
        if mode == "phone":  # digits only: no translation needed
            return self.send_json({"native": native, "english": native, "language": detected, "empty": False})
        if mode == "name":  # a name should be spelled in English letters, not translated
            try:
                roman, _ = sarvam.speech_to_text(audio, audio_type, detected, "translit")
            except sarvam.SarvamError:
                roman = native
            return self.send_json({"native": native, "english": roman or native, "language": detected, "empty": False})
        english = native
        if not detected.startswith("en"):
            # English straight from the audio: in testing, translating the transcript as text
            # turned "পা জ্বলছে" (feet burning) into "stomach"; audio-to-English got it right.
            try:
                english, _ = sarvam.speech_to_text(audio, audio_type, detected, "translate")
            except sarvam.SarvamError:
                english = ""
            if not english:
                english = sarvam.translate(native, detected, "en-IN")
        english = triage.short_answer_english(native, english)  # "না" must not become "Now"
        return self.send_json({"native": native, "english": english, "language": detected, "empty": False})

    def handle_next(self, data):
        """The next question for this patient, chosen from their earlier answers."""
        lang = data.get("lang", "en-IN")
        answers = data.get("answers") or {}
        step_id, number, total = flow.next_step(answers)
        if not step_id:
            return self.send_json({"done": True, "number": number, "total": total})
        texts, _ = script.texts_for(lang)
        return self.send_json({
            "done": False,
            "step": script.STEP_BY_ID[step_id],
            "text_key": flow.text_key(step_id, answers, texts),
            "number": number,
            "total": total,
        })

    def handle_readback(self, data):
        lang = data.get("lang", "en-IN")
        answers = data.get("answers") or {}
        english_answers(answers, lang)  # typed answers: so the read-back is built from English, then translated
        flags = triage.danger_flags(answers, script.STEPS)
        english = triage.readback_english(answers, flags)
        native = english
        if sarvam.key_is_set() and not lang.startswith("en"):
            native = sarvam.translate(english, "en-IN", lang)
        return self.send_json({"english": english, "native": native, "flags": flags,
                               "summary": triage.summary_lines(answers, flags, script.STEPS)})

    def handle_intake(self, data):
        lang = data.get("lang")
        if lang not in script.LANG_CODES:
            raise ValueError("Unknown language")
        token = (data.get("token") or "").strip()[:12]  # empty or taken: the store picks the next free one
        answers = data.get("answers") or {}
        english_name(answers, lang)
        english_answers(answers, lang)
        item = STORE.add(token, lang, answers, data.get("corrections") or [])
        return self.send_json(item, 201)

    def handle_login(self, data):
        token = auth.login(data.get("username"), data.get("password"), self.client_address[0])
        return self.send_json(auth.user_for(token), headers={"Set-Cookie": auth.session_cookie(token)})

    def handle_intake_action(self, parts, data, doctor):
        if len(parts) != 2:
            raise ValueError("Bad path")
        item_id, action = parts
        item = STORE.get(item_id)
        if not item:
            return self.send_error_json("Not found", 404)
        if action == "seen":
            seen = bool(data.get("seen", True))
            return self.send_json(STORE.update(item_id, seen=seen, seen_by=doctor["name"] if seen else None))
        if action == "take":  # this doctor is seeing the patient; others see "with Dr. X"
            taken = bool(data.get("take", True))
            return self.send_json(STORE.update(item_id, doctor=doctor if taken else None))
        if action == "plan":
            english = (data.get("text") or "").strip()[:900]
            if not english:
                raise ValueError("Plan is empty")
            if item["lang"].startswith("en"):
                native, back = english, english
            else:
                native = sarvam.translate(english, "en-IN", item["lang"])
                # Translate back so the doctor can check doses and numbers survived.
                back = sarvam.translate(native, item["lang"], "en-IN")
            plan = {"english": english, "native": native, "back": back, "confirmed": False, "written_by": doctor["name"]}
            return self.send_json(STORE.update(item_id, plan=plan))
        if action == "confirm":
            if not item.get("plan"):
                raise ValueError("No plan to confirm")
            return self.send_json(STORE.update(item_id, plan={**item["plan"], "confirmed": True, "approved_by": doctor["name"]}))
        raise ValueError("Unknown action")


def main():
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), Handler)
    mode = "live (Sarvam key set)" if sarvam.key_is_set() else "demo (Sarvam key not set)"
    print(f"Lakshan running on http://localhost:{port}  [{mode}]")
    print(f"  Patient kiosk: http://localhost:{port}/   Doctor view: http://localhost:{port}/doctor")
    if DEMO_LOGINS_CREATED:
        print("  Demo doctor accounts created (see README). Add real ones with: python -m app.auth add <user> \"<name>\"")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
