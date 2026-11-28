"""Danger-sign checks and the five-line summary.

Danger signs are found with fixed keyword lists and the patient's yes/no
answers, never by AI judgment. When an answer is unclear we flag it as
"unconfirmed" so a nurse checks it; we prefer a false alarm to a miss.
"""

import re

# Words that count as "yes" or "no", in English (from the translated answer)
# and in each spoken language (from the original transcript).
YES_WORDS = [
    "yes", "yeah", "yep", "haan", "han", "ha", "ji",
    "हाँ", "हां", "हा", "जी",
    "হ্যাঁ", "হাঁ", "হ্যা", "জি",
    "ହଁ", "ହଉ",
    "ಹೌದು",
    "ஆமா", "ஆம்", "ஆமாம்",
]
NO_WORDS = [
    "no", "nope", "not", "nahi", "nahin", "na",
    "नहीं", "नही", "ना",
    "না", "নাই", "নেই",
    "ନା", "ନାହିଁ",
    "ಇಲ್ಲ", "ಬೇಡ",
    "இல்லை", "இல்ல",
]

# Danger keywords looked for in any free-text answer.
DANGER_KEYWORDS = {
    "Chest pain": ["chest pain", "chest", "सीने", "छाती", "বুকে", "বুক", "ଛାତି", "ಎದೆ", "நெஞ்சு"],
    "Trouble breathing": ["breath", "breathing", "breathless", "सांस", "साँस", "दम फूल", "শ্বাস", "দম আটকে", "দম বন্ধ",
                          "dom atke", "ନିଶ୍ୱାସ", "ಉಸಿರು", "மூச்சு"],
    # Phrases, not bare "blood": "blood pressure" / রক্তচাপ must not raise a bleeding flag.
    "Heavy bleeding": ["bleeding", "blood in", "vomiting blood", "coughing blood", "coughing up blood",
                       "खून बह", "खून आ", "रक्तस्राव", "রক্ত পড়", "রক্তপাত", "ରକ୍ତ ବାହାର", "ರಕ್ತಸ್ರಾವ", "இரத்தப்போக்கு"],
    "Fainting": ["faint", "unconscious", "passed out", "बेहोश", "অজ্ঞান", "ବେହୋଷ", "ಮೂರ್ಛೆ", "மயக்கம்"],
    "Fits / seizure": ["seizure", "fits", "convulsion", "दौरा", "খিঁচুনি", "ಮೂರ್ಛೆ ರೋಗ", "வலிப்பு"],
}


UNSURE_WORDS = ["maybe", "sure", "know", "perhaps", "शायद", "पता", "জানি", "হয়তো"]


def _words(text):
    # Split on spaces and punctuation, not \w: Indic vowel signs are not \w in Python.
    return [w for w in re.split(r"[\s,.!?।॥;:\"'()\-]+", (text or "").lower()) if w]


def yes_no(native, english):
    """Returns "yes", "no" or "unclear" from both versions of an answer."""
    tokens = set(_words(native)) | set(_words(english))
    if any(w in tokens for w in UNSURE_WORDS):
        return "unclear"
    yes = any(w in tokens for w in YES_WORDS)
    no = any(w in tokens for w in NO_WORDS)
    if yes and not no:
        return "yes"
    if no and not yes:
        return "no"
    return "unclear"


def short_answer_english(native, english):
    """Fix the English for one- or two-word yes/no answers.

    Without context, speech-to-English can turn "না" (no) into "Now". When the
    patient's own words are just a yes or a no, the English says exactly that.
    """
    words = _words(native)
    if 0 < len(words) <= 2:
        verdict = yes_no(native, "")
        if verdict == "yes":
            return "Yes"
        if verdict == "no":
            return "No"
    return english


def keyword_signs(native, english):
    text = f"{native or ''} {english or ''}".lower()
    return [sign for sign, words in DANGER_KEYWORDS.items() if any(w in text for w in words)]


def danger_flags(answers, steps):
    """answers: {step_id: {"native", "english"}}. Returns a list of flag dicts.

    A keyword in free text is a weak signal, shown amber for a nurse, never red.
    It is never silently cleared: if the patient mentioned it but then said "no"
    to the direct question ("no chest pain" vs a misheard "no"), it stays amber
    as "mentioned, then said no" so a person decides.
    """
    flags = {}
    answered_no = set()
    for step in steps:
        sign = step.get("sign")
        ans = answers.get(step["id"])
        if not sign or not ans:
            continue
        verdict = yes_no(ans.get("native"), ans.get("english"))
        if verdict == "yes":
            flags[sign] = "confirmed"
        elif verdict == "unclear":
            flags.setdefault(sign, "unconfirmed")
        else:
            answered_no.add(sign)
    for step in steps:
        if step["kind"] != "open":
            continue
        ans = answers.get(step["id"]) or {}
        for sign in keyword_signs(ans.get("native"), ans.get("english")):
            flags.setdefault(sign, "mentioned, then said no" if sign in answered_no else "mentioned")
    order = {"confirmed": 0, "mentioned": 1, "unconfirmed": 2, "mentioned, then said no": 3}
    return [
        {"sign": s, "status": st}
        for s, st in sorted(flags.items(), key=lambda kv: (order[kv[1]], kv[0]))
    ]


def _english(answers, step_id, fallback="Not stated"):
    ans = answers.get(step_id) or {}
    text = (ans.get("english") or "").strip()
    if text and ans.get("unclear"):  # asked twice and still didn't fit the question
        return f'Unclear, please ask (heard "{text[:60]}")'
    return text[:160] if text else fallback


def since_text(answers):
    """How long, from the answer, or from the complaint if it already said "for 3 days"."""
    from .checks import duration_in  # local import: checks imports this module
    ans = answers.get("since") or {}
    from_complaint = duration_in(_english(answers, "complaint", ""))
    if ans and not (ans.get("unclear") and from_complaint):
        return _english(answers, "since")
    return f"{from_complaint} (from complaint)" if from_complaint else "Not stated"


NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पाँच": 5, "पांच": 5, "छह": 6, "छः": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10,
}


def severity(answers):
    if (answers.get("severity") or {}).get("unclear"):
        return _english(answers, "severity")
    text = _english(answers, "severity", "")
    native = (answers.get("severity") or {}).get("native", "")
    match = re.search(r"\b(10|[0-9])\b", f"{text} {native}")
    if match:
        return f"{match.group(1)}/10"
    for word in _words(text) + _words(native):
        if word in NUMBER_WORDS:
            return f"{NUMBER_WORDS[word]}/10"
    return text or "Not stated"


def followup_notes(answers, steps):
    """Short "Rash: yes · How it happened: fell from a ladder" notes from follow-up answers."""
    notes = []
    for step in steps or []:
        label = step.get("label")
        ans = answers.get(step["id"])
        if not label or not ans:
            continue
        if step["kind"] == "yesno":
            notes.append(f"{label}: {yes_no(ans.get('native'), ans.get('english'))}")
        else:
            notes.append(f"{label}: {_english(answers, step['id'])[:80]}")
    return notes


def summary_lines(answers, flags, steps=None):
    """The five English lines the doctor reads. Follow-up answers go on the complaint line."""
    danger = (
        "; ".join(f"{f['sign']} ({f['status']})" for f in flags) if flags else "None reported"
    )
    meds = _english(answers, "meds")
    allergies = _english(answers, "allergies")
    complaint = _english(answers, "complaint")
    notes = followup_notes(answers, steps)
    if notes:
        complaint += " · " + " · ".join(notes)
    return [
        {"label": "Complaint", "text": complaint},
        {"label": "Since", "text": since_text(answers)},
        {"label": "Severity", "text": severity(answers)},
        {"label": "Medicines / allergies", "text": f"{meds} | Allergies: {allergies}"},
        {"label": "Danger signs", "text": danger},
    ]


# Digits in the scripts Lakshan supports, mapped to 0-9.
_DIGITS = {}
for _start in (0x0966, 0x09E6, 0x0B66, 0x0BE6, 0x0CE6):  # Devanagari, Bengali, Odia, Tamil, Kannada
    for _i in range(10):
        _DIGITS[chr(_start + _i)] = str(_i)


# Digits said as words ("नौ आठ सात…"), which speech-to-text returns as words.
DIGIT_WORDS = {
    "zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "शून्य": "0", "ज़ीरो": "0", "जीरो": "0", "एक": "1", "दो": "2", "तीन": "3", "चार": "4",
    "पाँच": "5", "पांच": "5", "छह": "6", "छः": "6", "छे": "6", "सात": "7", "आठ": "8", "नौ": "9",
    # English number words as Hindi and Bengali speech-to-text writes them ("एट फोर टू…")
    "वन": "1", "टू": "2", "थ्री": "3", "फोर": "4", "फ़ोर": "4", "फाइव": "5", "फ़ाइव": "5",
    "सिक्स": "6", "सेवन": "7", "एट": "8", "ऐट": "8", "नाइन": "9", "नाईन": "9",
    "ওয়ান": "1", "টু": "2", "থ্রি": "3", "ফোর": "4", "ফাইভ": "5", "সিক্স": "6", "সেভেন": "7", "এইট": "8", "নাইন": "9",
    "শূন্য": "0", "জিরো": "0", "এক": "1", "দুই": "2", "তিন": "3", "চার": "4",
    "পাঁচ": "5", "ছয়": "6", "ছয়": "6", "সাত": "7", "আট": "8", "নয়": "9", "নয়": "9",
}


def _digits_in(text):
    out = []
    for word in _words(text):
        if word in DIGIT_WORDS:
            out.append(DIGIT_WORDS[word])
            continue
        out.extend(_DIGITS.get(c, c) for c in word if c.isdigit() or c in _DIGITS)
    return "".join(c for c in out if c in "0123456789")


def parse_phone(*texts):
    """A 10-digit Indian mobile number from spoken/typed text, or "" if unclear.

    Accepts digits in Indian scripts, digits said as words (Hindi, Bengali,
    English), spaces and dashes, and a leading +91 or 0.
    """
    for text in texts:
        digits = _digits_in(text)
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        elif len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]
        if len(digits) == 10 and digits[0] in "6789":
            return digits
    return ""


NAME_LEAD_INS = [
    "my name is", "name is", "i am", "i'm", "mera naam", "mera nam", "amar naam", "amar nam", "amar nām",
    "मेरा नाम", "नाम", "আমার নাম", "নাম", "ମୋ ନାମ", "ನನ್ನ ಹೆಸರು", "என் பெயர்",
]
NAME_TAILS = ["hai", "है", "হয়", "।", "."]


def clean_name(text):
    """Strip "my name is" / "मेरा नाम … है" around a spoken name and tidy capitals."""
    name = (text or "").strip().strip("।.")
    lower = name.lower()
    for lead in sorted(NAME_LEAD_INS, key=len, reverse=True):
        if lower.startswith(lead + " "):  # whole words only: "नामदेव" is a name, not "नाम"+"देव"
            name = name[len(lead):].strip(" ,:-")
            break
    for tail in NAME_TAILS:
        if name.lower().endswith(" " + tail) or name.endswith(tail):
            name = name[: -len(tail)].strip()
    if name.isascii():
        name = " ".join(w.capitalize() for w in name.split())
    return name[:60]


def patient_info(answers):
    """Name (as spoken, plus English letters) and phone, for matching repeat visits."""
    name = answers.get("name") or {}
    phone_ans = answers.get("phone") or {}
    phone = parse_phone(phone_ans.get("native"), phone_ans.get("english"))
    english_name = clean_name(name.get("english") or name.get("native"))
    if english_name and not english_name.isascii():  # doctor always reads the name in English letters
        from .romanize import romanize
        english_name = clean_name(romanize(english_name))
    from . import flow  # local import: flow imports this module
    return {
        "gender": flow.gender(answers),
        "age": flow.age(answers),
        "name": "Name unclear" if name.get("unclear") else (english_name or "Name not given"),
        "name_native": "" if name.get("unclear") else clean_name(name.get("native")),
        "phone": phone,
        "phone_said": bool(phone_ans) and not phone and yes_no(phone_ans.get("native"), phone_ans.get("english")) != "no",
    }


def readback_english(answers, flags):
    """A short sentence read back to the patient (translated before speaking)."""
    parts = []
    info = patient_info(answers)
    if info["name_native"] or info["name"] not in ("Name not given", "Name unclear"):
        parts.append(f"Your name: {info['name']}.")
    if info["phone"]:
        parts.append(f"Your number ends in {' '.join(info['phone'][-4:])}.")
    parts.append(f"You said: {_english(answers, 'complaint', 'no main problem')}.")
    since = since_text(answers).replace(" (from complaint)", "")
    if since != "Not stated" and not since.startswith("Unclear"):
        parts.append(f"Since when: {since}.")
    confirmed = [f["sign"].lower() for f in flags if f["status"] == "confirmed"]
    if confirmed:
        parts.append("You also said you have " + ", ".join(confirmed) + ".")
    return " ".join(parts)
