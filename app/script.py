"""The fixed intake script: what Lakshan says at each step, in each language.

Hindi and Bengali are written by hand. Odia, Kannada and Tamil are translated
from English by Sarvam on first use and cached; without a key they fall back
to English so the screens still work.
"""

from . import sarvam

LANGUAGES = [
    {"code": "bn-IN", "name": "বাংলা", "english": "Bengali"},
    {"code": "hi-IN", "name": "हिन्दी", "english": "Hindi"},
    # Prompts for these three are machine-translated and not yet checked by a native speaker.
    {"code": "od-IN", "name": "ଓଡ଼ିଆ", "english": "Odia", "beta": True},
    {"code": "kn-IN", "name": "ಕನ್ನಡ", "english": "Kannada", "beta": True},
    {"code": "ta-IN", "name": "தமிழ்", "english": "Tamil", "beta": True},
    {"code": "en-IN", "name": "English", "english": "English"},
]
LANG_CODES = {l["code"] for l in LANGUAGES}

# Every question Lakshan can ask. kind: yesno | open | name | phone | gender | number.
# "sign" marks a danger sign (a "yes" shows red); "label" is how the doctor sees the answer.
# Which of these are asked, and in what order, is decided in flow.py.
STEPS = [
    {"id": "consent", "kind": "yesno"},
    {"id": "name", "kind": "name"},
    {"id": "phone", "kind": "phone"},
    {"id": "gender", "kind": "gender"},
    {"id": "age", "kind": "number"},
    {"id": "complaint", "kind": "open"},
    # Follow-ups chosen from what the patient described
    {"id": "fever_rash", "kind": "yesno", "sign": "Fever with rash", "label": "Rash"},
    {"id": "fever_chills", "kind": "yesno", "label": "Shivering"},
    {"id": "cough_blood", "kind": "yesno", "sign": "Coughing blood", "label": "Blood in cough"},
    {"id": "cough_long", "kind": "yesno", "label": "Cough over 2 weeks"},
    {"id": "stomach_blood", "kind": "yesno", "sign": "Blood in vomit or stool", "label": "Blood in vomit/stool"},
    {"id": "stomach_water", "kind": "yesno", "sign": "Cannot keep water down", "label": "Cannot keep water down"},
    {"id": "injury_how", "kind": "open", "label": "How it happened"},
    {"id": "injury_head", "kind": "yesno", "sign": "Head injury", "label": "Hit head"},
    {"id": "head_sudden", "kind": "yesno", "sign": "Sudden severe headache", "label": "Sudden/worst headache"},
    {"id": "head_weak", "kind": "yesno", "sign": "Stroke signs", "label": "Blurred vision or one-sided weakness"},
    {"id": "sugar_wound", "kind": "yesno", "label": "Non-healing foot wound"},
    {"id": "sugar_check", "kind": "open", "label": "Last sugar check"},
    {"id": "urine_burn", "kind": "yesno", "label": "Burning or blood in urine"},
    {"id": "women_period", "kind": "open", "label": "Last period started"},
    # Danger signs, asked of everyone (pregnancy only of women of childbearing age)
    {"id": "danger_chest", "kind": "yesno", "sign": "Chest pain"},
    {"id": "danger_breath", "kind": "yesno", "sign": "Trouble breathing"},
    {"id": "danger_bleed", "kind": "yesno", "sign": "Heavy bleeding"},
    {"id": "danger_faint", "kind": "yesno", "sign": "Fainting"},
    {"id": "danger_preg", "kind": "yesno", "sign": "Possible pregnancy"},
    {"id": "since", "kind": "open"},
    {"id": "severity", "kind": "open"},
    {"id": "meds", "kind": "open"},
    {"id": "allergies", "kind": "open"},
]
STEP_BY_ID = {s["id"]: s for s in STEPS}

TEXT = {
    "en-IN": {
        # On-screen button labels, so the kiosk needs no English
        "ui_hold": "Hold to speak",
        "ui_listening": "Listening… let go when done",
        "ui_understanding": "Understanding…",
        "ui_hear_again": "Hear again",
        "ui_type": "Type instead",
        "ui_type_placeholder": "Type the answer",
        "ui_next": "Next",
        "ui_next_patient": "Next patient",
        "ui_yes": "Yes",
        "ui_no": "No",
        "ui_man": "Man",
        "ui_woman": "Woman",
        "ui_other": "Other",
        "welcome": "Tap your language, or just start speaking.",
        "consent": "I will record what you say so the doctor can read it. Say yes to continue.",
        "name": "What is your name?",
        "phone": "Say your mobile number, one digit at a time. If you have no phone, say no.",
        "gender": "Are you a man or a woman?",
        "age": "How old are you?",
        "complaint": "Tell me what is troubling you, in your own words.",
        "fever_rash": "Do you have a rash or red spots on your skin?",
        "fever_chills": "Do you shiver with the fever?",
        "cough_blood": "Is there blood when you cough?",
        "cough_long": "Has the cough lasted more than two weeks?",
        "stomach_blood": "Is there blood in your vomit or stool?",
        "stomach_water": "Do you vomit as soon as you drink water?",
        "injury_how": "How did it happen?",
        "injury_head": "Did you hit your head?",
        "head_sudden": "Did the headache start suddenly, or is it the worst you have ever had?",
        "head_weak": "Is your vision blurred, or is one side of your body weak?",
        "sugar_wound": "Do you have a wound on your feet that is not healing?",
        "sugar_check": "When did you last check your sugar?",
        "urine_burn": "Is there burning or blood when you pass urine?",
        "women_period": "When did your last period start?",
        "danger_chest": "Do you have chest pain? Say yes or no.",
        "danger_breath": "Do you have trouble breathing?",
        "danger_bleed": "Are you bleeding heavily?",
        "danger_faint": "Have you fainted recently?",
        "danger_preg": "Could you be pregnant?",
        "since": "Since when have you had this problem?",
        "severity": "From one to ten, how bad is it?",
        "meds": "Which medicines do you take? If you don't know the name, say what it looks like.",
        "allergies": "Are you allergic to any medicine?",
        "readback_ask": "Is that right? Say yes or no.",
        "change": "Tell me what I should change.",
        "done": "Thank you. Your doctor will read this. Please keep your token.",
        "retry": "I could not hear you clearly. Hold the tablet closer and speak again.",
        "hint_name": "Please say your name, for example: My name is Asha.",
        "hint_age": "Please say your age in years, for example: thirty five.",
        "hint_since": "Since when? Please say how many days, weeks or months.",
        "hint_severity": "Please say one number from 1 to 10, or tap a number.",
        "hint_again": "Sorry, I did not catch that. Please say it again.",
        "hint_phone": "Please say your 10 digit mobile number, one digit at a time. Or say: no phone.",
        "ui_hold_longer": "Keep holding the button while you speak.",
        "no_consent": "That is fine. Please wait for your token to be called.",
    },
    "hi-IN": {
        # On-screen button labels, so the kiosk needs no English
        "ui_hold": "दबाकर बोलिए",
        "ui_listening": "सुन रहा हूँ… बोलकर छोड़िए",
        "ui_understanding": "समझ रहा हूँ…",
        "ui_hear_again": "फिर से सुनिए",
        "ui_type": "लिखकर बताइए",
        "ui_type_placeholder": "जवाब लिखिए",
        "ui_next": "आगे",
        "ui_next_patient": "अगला मरीज़",
        "ui_yes": "हाँ",
        "ui_no": "नहीं",
        "ui_man": "पुरुष",
        "ui_woman": "महिला",
        "ui_other": "अन्य",
        "welcome": "अपनी भाषा चुनिए, या बस बोलना शुरू कीजिए।",
        "consent": "मैं आपकी बात रिकॉर्ड करूँगा ताकि डॉक्टर पढ़ सकें। आगे बढ़ने के लिए हाँ बोलिए।",
        "name": "आपका नाम क्या है?",
        "phone": "अपना मोबाइल नंबर एक-एक अंक करके बोलिए। फ़ोन नहीं है तो नहीं बोलिए।",
        "gender": "आप पुरुष हैं या महिला?",
        "age": "आपकी उम्र कितनी है?",
        "complaint": "अपनी परेशानी अपने शब्दों में बताइए।",
        "fever_rash": "क्या त्वचा पर दाने या लाल चकत्ते हैं?",
        "fever_chills": "क्या बुखार के साथ कंपकंपी होती है?",
        "cough_blood": "क्या खांसी में खून आता है?",
        "cough_long": "क्या खांसी दो हफ़्ते से ज़्यादा से है?",
        "stomach_blood": "क्या उल्टी या मल में खून आता है?",
        "stomach_water": "क्या पानी पीते ही उल्टी हो जाती है?",
        "injury_how": "यह कैसे हुआ?",
        "injury_head": "क्या सिर पर चोट लगी?",
        "head_sudden": "क्या सिर दर्द अचानक शुरू हुआ, या अब तक का सबसे तेज़ दर्द है?",
        "head_weak": "क्या धुंधला दिखता है, या शरीर का एक हिस्सा कमज़ोर लगता है?",
        "sugar_wound": "क्या पैर में कोई घाव है जो भर नहीं रहा?",
        "sugar_check": "आपने आखिरी बार शुगर कब जाँची थी?",
        "urine_burn": "क्या पेशाब में जलन या खून आता है?",
        "women_period": "आपकी पिछली माहवारी कब शुरू हुई थी?",
        # Hindi verbs change with gender: "__f" versions are used for women.
        "danger_faint__f": "क्या आप हाल में बेहोश हुई हैं?",
        "meds__f": "आप कौन सी दवाइयाँ लेती हैं? नाम न पता हो तो बताइए दवा कैसी दिखती है।",
        "injury_head__f": "क्या आपके सिर पर चोट लगी?",
        "danger_chest": "क्या आपके सीने में दर्द है? हाँ या नहीं बोलिए।",
        "danger_breath": "क्या आपको साँस लेने में तकलीफ़ है?",
        "danger_bleed": "क्या आपको ज़्यादा खून बह रहा है?",
        "danger_faint": "क्या आप हाल में बेहोश हुए हैं?",
        "danger_preg": "क्या आप गर्भवती हो सकती हैं?",
        "since": "यह परेशानी कब से है?",
        "severity": "एक से दस में, परेशानी कितनी ज़्यादा है?",
        "meds": "आप कौन सी दवाइयाँ लेते हैं? नाम न पता हो तो बताइए दवा कैसी दिखती है।",
        "allergies": "क्या किसी दवा से आपको एलर्जी है?",
        "readback_ask": "क्या यह सही है? हाँ या नहीं बोलिए।",
        "change": "क्या बदलना है, बताइए।",
        "done": "धन्यवाद। डॉक्टर इसे पढ़ेंगे। अपना टोकन संभाल कर रखिए।",
        "retry": "आवाज़ साफ़ नहीं आई। टैबलेट पास रखकर फिर से बोलिए।",
        "hint_name": "कृपया अपना नाम बताइए, जैसे: मेरा नाम आशा है।",
        "hint_age": "अपनी उम्र साल में बताइए, जैसे: पैंतीस।",
        "hint_since": "कब से? कितने दिन, हफ्ते या महीने, यह बताइए।",
        "hint_severity": "एक से दस तक एक नंबर बोलिए, या नंबर दबाइए।",
        "hint_again": "माफ़ कीजिए, समझ नहीं आया। फिर से बोलिए।",
        "hint_phone": "अपना 10 अंकों का मोबाइल नंबर, एक-एक अंक करके बोलिए। या बोलिए: फ़ोन नहीं है।",
        "ui_hold_longer": "बोलते समय बटन दबाए रखिए।",
        "no_consent": "कोई बात नहीं। अपने टोकन का इंतज़ार कीजिए।",
    },
    "bn-IN": {
        # On-screen button labels, so the kiosk needs no English
        "ui_hold": "চেপে ধরে বলুন",
        "ui_listening": "শুনছি… বলা হলে ছেড়ে দিন",
        "ui_understanding": "বুঝছি…",
        "ui_hear_again": "আবার শুনুন",
        "ui_type": "লিখে জানান",
        "ui_type_placeholder": "উত্তর লিখুন",
        "ui_next": "এগিয়ে যান",
        "ui_next_patient": "পরের রোগী",
        "ui_yes": "হ্যাঁ",
        "ui_no": "না",
        "ui_man": "পুরুষ",
        "ui_woman": "মহিলা",
        "ui_other": "অন্যান্য",
        "welcome": "আপনার ভাষা বেছে নিন, অথবা কথা বলা শুরু করুন।",
        "consent": "ডাক্তার যাতে পড়তে পারেন, তাই আমি আপনার কথা রেকর্ড করব। এগোতে হ্যাঁ বলুন।",
        "name": "আপনার নাম কী?",
        "phone": "আপনার মোবাইল নম্বর একটা একটা সংখ্যা করে বলুন। ফোন না থাকলে না বলুন।",
        "gender": "আপনি পুরুষ না মহিলা?",
        "age": "আপনার বয়স কত?",
        "complaint": "আপনার সমস্যার কথা নিজের ভাষায় বলুন।",
        "fever_rash": "গায়ে কি র‍্যাশ বা লাল দাগ বেরিয়েছে?",
        "fever_chills": "জ্বরের সাথে কি কাঁপুনি হয়?",
        "cough_blood": "কাশির সাথে কি রক্ত আসে?",
        "cough_long": "কাশি কি দুই সপ্তাহের বেশি হয়ে গেছে?",
        "stomach_blood": "বমি বা পায়খানায় কি রক্ত আসে?",
        "stomach_water": "জল খেলেই কি বমি হয়ে যায়?",
        "injury_how": "এটা কীভাবে হলো?",
        "injury_head": "মাথায় কি চোট লেগেছে?",
        "head_sudden": "মাথাব্যথা কি হঠাৎ শুরু হয়েছে, বা এত তীব্র ব্যথা আগে কখনো হয়নি?",
        "head_weak": "চোখে কি ঝাপসা দেখছেন, বা শরীরের এক দিক দুর্বল লাগছে?",
        "sugar_wound": "পায়ে কি এমন কোনো ঘা আছে যা শুকোচ্ছে না?",
        "sugar_check": "শেষ কবে সুগার পরীক্ষা করিয়েছিলেন?",
        "urine_burn": "প্রস্রাবের সময় কি জ্বালা করে বা রক্ত আসে?",
        "women_period": "আপনার শেষ মাসিক কবে শুরু হয়েছিল?",
        "danger_chest": "আপনার কি বুকে ব্যথা হচ্ছে? হ্যাঁ বা না বলুন।",
        "danger_breath": "আপনার কি শ্বাস নিতে কষ্ট হচ্ছে?",
        "danger_bleed": "আপনার কি অনেক রক্ত পড়ছে?",
        "danger_faint": "আপনি কি সম্প্রতি অজ্ঞান হয়ে গিয়েছিলেন?",
        "danger_preg": "আপনি কি গর্ভবতী হতে পারেন?",
        "since": "এই সমস্যা কত দিন ধরে?",
        "severity": "এক থেকে দশের মধ্যে, কষ্ট কতটা বেশি?",
        "meds": "আপনি কী কী ওষুধ খান? নাম না জানলে ওষুধটা দেখতে কেমন বলুন।",
        "allergies": "কোনো ওষুধে কি আপনার অ্যালার্জি আছে?",
        "readback_ask": "এটা কি ঠিক? হ্যাঁ বা না বলুন।",
        "change": "কী বদলাতে হবে, বলুন।",
        "done": "ধন্যবাদ। ডাক্তার এটা পড়বেন। আপনার টোকেন রেখে দিন।",
        "retry": "কথা পরিষ্কার শোনা যায়নি। ট্যাবলেট কাছে ধরে আবার বলুন।",
        "hint_name": "দয়া করে আপনার নাম বলুন, যেমন: আমার নাম আশা।",
        "hint_age": "আপনার বয়স কত বছর বলুন, যেমন: পঁয়ত্রিশ।",
        "hint_since": "কবে থেকে? কত দিন, সপ্তাহ বা মাস, বলুন।",
        "hint_severity": "এক থেকে দশের মধ্যে একটা সংখ্যা বলুন, বা সংখ্যাটা চাপুন।",
        "hint_again": "দুঃখিত, বুঝতে পারিনি। আবার বলুন।",
        "hint_phone": "আপনার ১০ সংখ্যার মোবাইল নম্বর, একটা একটা করে বলুন। অথবা বলুন: ফোন নেই।",
        "ui_hold_longer": "বলার সময় বোতাম চেপে ধরে রাখুন।",
        "no_consent": "ঠিক আছে। আপনার টোকেন ডাকার জন্য অপেক্ষা করুন।",
    },
}

_cache = {}


def is_fixed_prompt(text, lang):
    """True for the kiosk's own wording, which every patient hears the same.

    Read-backs and doctors' plans carry a patient's details and are never fixed.
    """
    texts = TEXT.get(lang) or _cache.get(lang) or {}
    return bool(text) and text in texts.values()


def texts_for(lang):
    """All prompt strings for one language, translating once if needed."""
    if lang in TEXT:
        return dict(TEXT[lang]), True
    if lang in _cache:
        return dict(_cache[lang]), True
    if not sarvam.key_is_set():
        return dict(TEXT["en-IN"]), False
    english = TEXT["en-IN"]
    try:
        translated = {k: sarvam.translate(v, "en-IN", lang) for k, v in english.items()}
    except sarvam.SarvamError:
        return dict(english), False
    _cache[lang] = translated
    return dict(translated), True
