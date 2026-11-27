"""Thin client for the Sarvam AI REST APIs (speech-to-text, translate, text-to-speech).

Uses only the Python standard library so the app runs with no pip installs.
Every call raises SarvamError with a short, user-safe message on failure.
"""

import json
import os
import urllib.error
import urllib.request
import uuid

BASE_URL = "https://api.sarvam.ai"
STT_MODEL = os.environ.get("SARVAM_STT_MODEL", "saaras:v3")
TTS_MODEL = os.environ.get("SARVAM_TTS_MODEL", "bulbul:v3")
TTS_SPEAKER = os.environ.get("SARVAM_TTS_SPEAKER", "")  # empty = Sarvam's default voice
TIMEOUT = 60


class SarvamError(Exception):
    pass


def api_key():
    return os.environ.get("SARVAM_API_KEY", "").strip()


def key_is_set():
    return bool(api_key())


def _request(path, body, content_type):
    if not key_is_set():
        raise SarvamError("Sarvam key not set")
    req = urllib.request.Request(
        BASE_URL + path,
        data=body,
        method="POST",
        headers={"api-subscription-key": api_key(), "Content-Type": content_type},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:300]
        raise SarvamError(f"Sarvam returned {e.code}: {detail}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise SarvamError(f"Could not reach Sarvam: {e}") from e


def _multipart(fields, file_bytes, filename, file_type):
    boundary = "----lakshan" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        )
    parts.append(
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f"Content-Type: {file_type}\r\n\r\n"
        ).encode()
        + file_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def speech_to_text(audio, audio_type, language_code="unknown", mode="transcribe"):
    """Returns (transcript, detected_language_code).

    mode="transcribe" keeps the spoken language (code-mixed speech is sent as-is);
    mode="translate" returns English.
    """
    ext = "webm" if "webm" in audio_type else ("ogg" if "ogg" in audio_type else "wav")
    body, ctype = _multipart(
        {"model": STT_MODEL, "mode": mode, "language_code": language_code},
        audio,
        f"speech.{ext}",
        audio_type.split(";")[0] or "audio/webm",
    )
    data = _request("/speech-to-text", body, ctype)
    return (data.get("transcript") or "").strip(), data.get("language_code") or language_code


def translate(text, source, target):
    if not text or source == target:
        return text
    payload = {"input": text[:1000], "source_language_code": source, "target_language_code": target}
    data = _request("/translate", json.dumps(payload).encode(), "application/json")
    return data.get("translated_text", text)


def transliterate(text, source, target="en-IN"):
    """Same words in another script, e.g. a Bengali name in English letters."""
    if not text or source == target:
        return text
    payload = {"input": text[:1000], "source_language_code": source, "target_language_code": target}
    data = _request("/transliterate", json.dumps(payload).encode(), "application/json")
    return data.get("transliterated_text", text)


def text_to_speech(text, language_code):
    """Returns base64 WAV audio, or raises SarvamError."""
    payload = {"text": text[:1500], "language_code": language_code, "model": TTS_MODEL}
    if TTS_SPEAKER:
        payload["speaker"] = TTS_SPEAKER
    data = _request("/text-to-speech", json.dumps(payload).encode(), "application/json")
    audios = data.get("audios") or []
    if not audios:
        raise SarvamError("Sarvam returned no audio")
    return "".join(audios)
