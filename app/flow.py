"""Which question to ask next, based on what the patient has said so far.

Fixed rules, not AI: the same answers always give the same questions, and
every rule is tested. Follow-ups come from keywords in the patient's own
description (in English and in their language); the pregnancy question is
asked only of women aged 12 to 50 (or of unknown age).
"""

import re

from . import triage

# The problem comes right after consent, so patients reach the part that matters before
# the form-like questions. Gender and age still come before the follow-ups that need them.
START = ["consent", "complaint", "name", "phone", "gender", "age"]
DANGER = ["danger_chest", "danger_breath", "danger_bleed", "danger_faint"]
END = ["since", "severity", "meds", "allergies"]
MAX_TOPICS = 2  # keep the intake short: at most 4 follow-up questions

# topic -> (keywords in the complaint, follow-up questions)
TOPICS = [
    ("injury", ["fell", "fall down", "injur", "accident", "hurt myself", "got cut", "cut my", "गिर", "चोट", "এক্সিডেন্ট",
                "পড়ে গেছি", "আঘাত", "কেটে", "ପଡ଼ି", "ଆଘାତ"], ["injury_how", "injury_head"]),
    # Chest pain and breathlessness are asked about by the danger questions every patient gets,
    # so this topic adds no questions; it only stops a wrong guess (headache, stomach) by the classifier.
    ("chest", ["chest", "breath", "सीने", "सीना", "छाती", "सांस", "साँस", "দম", "বুক", "শ্বাস", "ଛାତି", "ନିଶ୍ୱାସ"], []),
    ("headache", ["headache", "head pain", "head hurts", "सिर दर्द", "सिरदर्द", "माथा", "মাথা ব্যথা", "মাথাব্যথা",
                  "মাথা ধরে", "ମୁଣ୍ଡ ବିନ୍ଧା"], ["head_sudden", "head_weak"]),
    ("fever", ["fever", "temperature", "बुखार", "ज्वर", "জ্বর", "ଜ୍ୱର", "ಜ್ವರ", "காய்ச்சல்"], ["fever_rash", "fever_chills"]),
    ("cough", ["cough", "phlegm", "खांसी", "खाँसी", "बलगम", "কাশি", "কফ", "କାଶ", "ಕೆಮ್ಮು", "இருமல்"],
     ["cough_blood", "cough_long"]),
    ("stomach", ["stomach", "abdomen", "belly", "vomit", "loose motion", "diarrh", "hemorrhoid", "haemorrhoid", "piles", "पेट", "बवासीर", "हेमोरोइड", "पाइल्स", "অর্শ", "পাইলস", "उल्टी", "दस्त",
                 "পেট", "বমি", "পাতলা পায়খানা", "ପେଟ", "ବାନ୍ତି"], ["stomach_blood", "stomach_water"]),
    ("sugar", ["sugar", "diabet", "शुगर", "सुगर", "डायबिटीज", "মধুমেহ", "সুগার", "ডায়াবেটিস"],
     ["sugar_wound", "sugar_check"]),
    ("urine", ["urine", "urinat", "पेशाब", "মূত্র", "প্রস্রাব", "পেচ্ছাপ"], ["urine_burn"]),
    ("women", ["period", "menstru", "white discharge", "माहवारी", "पीरियड", "মাসিক", "পিরিয়ড"], ["women_period"]),
]

MALE = ["man", "male", "boy", "gents", "purush", "aadmi", "admi", "chhele", "पुरुष", "आदमी", "लड़का", "मर्द",
        "পুরুষ", "ছেলে", "ପୁରୁଷ", "ಗಂಡು", "ஆண்"]
FEMALE = ["woman", "female", "girl", "lady", "mahila", "aurat", "meye", "mohila", "महिला", "औरत", "लड़की", "स्त्री",
          "মহিলা", "মেয়ে", "মেয়ে", "নারী", "ମହିଳା", "ಹೆಣ್ಣು", "பெண்"]


def gender(answers):
    """"female", "male" or "" from the gender answer."""
    ans = answers.get("gender") or {}
    words = set(triage._words(ans.get("native"))) | set(triage._words(ans.get("english")))
    is_f = any(w in words for w in FEMALE)
    is_m = any(w in words for w in MALE)
    if is_f and not is_m:
        return "female"
    if is_m and not is_f:
        return "male"
    return ""


def age(answers):
    """Age in years, or None. Reads digits in any Indian script, or 1-10 said as words."""
    ans = answers.get("age") or {}
    for text in (ans.get("english"), ans.get("native")):
        digits = "".join(triage._DIGITS.get(c, c) for c in (text or ""))
        match = re.search(r"\d{1,3}", digits)
        if match and 0 < int(match.group()) < 120:
            return int(match.group())
    for word in triage._words(ans.get("english")) + triage._words(ans.get("native")):
        if word in triage.NUMBER_WORDS:
            return triage.NUMBER_WORDS[word]
    return None


def topics(answers):
    """Topics in the patient's own description, in the order of TOPICS.

    Exact keywords first. If they find nothing, the trained classifier gets a
    say, but only when it is confident (see classifier.topics).
    """
    from . import classifier  # local import: classifier imports this module

    ans = answers.get("complaint") or {}
    text = f"{ans.get('native', '')} {ans.get('english', '')}".lower()
    found = [name for name, words, _ in TOPICS if any(w in text for w in words)]
    if not found:
        guessed = set(classifier.topics(ans.get("english", "")) + classifier.topics(ans.get("native", "")))
        found = [name for name, _, _ in TOPICS if name in guessed]
    if gender(answers) != "female":
        found = [t for t in found if t != "women"]
    return found[:MAX_TOPICS]


def plan(answers):
    """The full list of question ids for this patient, given what we know so far."""
    order = list(START)
    for name, _, questions in TOPICS:
        if name in topics(answers):
            order += questions
    order += DANGER
    years = age(answers)
    if gender(answers) == "female" and (years is None or 12 <= years <= 50):
        order.append("danger_preg")
        if "women" not in topics(answers):
            order.append("women_period")
    order += END
    return order


def _complaint_says_how_long(answers):
    from .checks import duration_in  # local import: checks imports triage, which imports flow
    return bool(duration_in(((answers.get("complaint") or {}).get("english") or "")))


def next_step(answers):
    """(step_id, number, total) for the next unanswered question, or (None, total, total)."""
    order = plan(answers)
    for i, step_id in enumerate(order):
        if step_id == "since" and _complaint_says_how_long(answers):
            continue  # "fever for 3 days" already answers "since when?"
        if step_id not in answers:
            return step_id, i + 1, len(order)
    return None, len(order), len(order)


def text_key(step_id, answers, texts):
    """Use the feminine wording ("…लेती हैं") when the patient is a woman and it exists."""
    if gender(answers) == "female" and f"{step_id}__f" in texts:
        return f"{step_id}__f"
    return step_id
