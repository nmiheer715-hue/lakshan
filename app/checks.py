"""Does an answer fit the question it was given for?

Speech-to-text returns *something* for almost any sound: a cut-off "is", a
"hello" said to test the mic. Those must not reach the doctor as a name or a
pain score. When an answer doesn't fit, the kiosk asks once more with an
example; if it still doesn't fit, the answer is kept but marked unclear.
"""
import re

from . import triage

# Words that are never an answer on their own.
FILLERS = {
    "hello", "hi", "hey", "ok", "okay", "hmm", "hm", "um", "uh", "huh", "is", "the", "a",
    "what", "sorry", "thanks", "thank you", "namaste", "namaskar", "hello hello",
    "हेलो", "हैलो", "नमस्ते", "हाँ जी", "ओके", "হ্যালো", "নমস্কার", "ওকে",
}
YES_NO = {"yes", "no", "yeah", "nope", "haan", "han", "nahi", "na"}

_NUM = r"(\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|few|a few|couple of|several)"
_UNIT = r"(hours?|days?|weeks?|months?|years?|hrs?)"
DURATION = re.compile(
    rf"\b{_NUM}(\s*(-|to|or)\s*{_NUM})?\s+{_UNIT}\b|\b(yesterday|today|last night|this morning|since morning|since last \w+)\b",
    re.IGNORECASE,
)
# Native duration words, for when the English translation is missing or odd.
NATIVE_DURATION = ("दिन", "हफ्ते", "हफ़्ते", "सप्ताह", "महीने", "महीना", "साल", "घंटे", "कल",
                   "দিন", "সপ্তাহ", "হপ্তা", "মাস", "বছর", "ঘণ্টা", "কাল", "গতকাল")


def _norm(text):
    return re.sub(r"[^\w\s]", " ", (text or "").lower()).strip()


def _is_filler(native, english, extra=()):
    words = {_norm(native), _norm(english)} - {""}
    if not words:
        return True
    return all(" ".join(w.split()) in FILLERS | set(extra) for w in words)


def duration_in(text):
    """'2-3 days' from 'fever for like past 2-3 days and…', or ''."""
    match = DURATION.search(text or "")
    return match.group(0) if match else ""


def check(step_id, kind, native, english):
    """None if the answer fits, else the key of a hint to ask again with."""
    native, english = (native or "").strip(), (english or "").strip()
    if kind in ("yesno", "gender"):
        return None  # these have tap buttons
    if kind == "phone":
        if triage.parse_phone(native, english) or triage.yes_no(native, english) == "no":
            return None  # a valid number, or "no phone"
        return "hint_phone"
    if kind == "name":
        name = triage.clean_name(english) or triage.clean_name(native)
        if _is_filler(native, english, YES_NO) or _is_filler(name, name, YES_NO) or re.search(r"\d", name):
            return "hint_name"
        return None
    if kind == "number":  # age
        found = re.search(r"\b(\d{1,3})\b", f"{english} {native}")
        if not found and not any(w in triage.NUMBER_WORDS for w in (english + " " + native).lower().split()):
            return "hint_age"
        return None
    if step_id == "since":
        if duration_in(english) or re.search(r"\d", f"{english}{native}") or any(w in native for w in NATIVE_DURATION):
            return None
        return "hint_since"
    if step_id == "severity":
        return None if triage.severity({"severity": {"native": native, "english": english}}).endswith("/10") else "hint_severity"
    # Open answers: "no" is a real answer to medicines or allergies, a lone "hello" is not.
    return "hint_again" if _is_filler(native, english) else None
