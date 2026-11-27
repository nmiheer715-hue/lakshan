"""Offline romanisation of names in Devanagari, Bengali and Odia script.

Used when Sarvam is not available, so the doctor always sees a name in
English letters ("ঝর্ণা মন্ডল" -> "Jharna Mandal", "रमेश यादव" -> "Ramesh Yadav").
It follows common Indian name spellings rather than a strict scheme: the
inherent vowel is written "a" and dropped at the end of a word.
"""

# Consonants, shared by the three scripts (offsets from the block start are the same).
CONSONANTS = [
    "k", "kh", "g", "gh", "ng", "ch", "chh", "j", "jh", "n", "t", "th", "d", "dh", "n",
    "t", "th", "d", "dh", "n", "n", "p", "ph", "b", "bh", "m", "y", "r", "r", "l", "l", "l", "v", "sh", "sh", "s", "h",
]
# Vowel letters (independent) and vowel signs (matras), by offset.
# Long ई/ঈ is written "i" and long ऊ "u", as in most name spellings (Sunita, Devi, Pooja aside).
VOWELS = {0x05: "a", 0x06: "aa", 0x07: "i", 0x08: "i", 0x09: "u", 0x0A: "u", 0x0B: "ri",
          0x0F: "e", 0x10: "ai", 0x13: "o", 0x14: "au"}
SIGNS = {0x3E: "a", 0x3F: "i", 0x40: "i", 0x41: "u", 0x42: "u", 0x43: "ri",
         0x47: "e", 0x48: "ai", 0x4B: "o", 0x4C: "au"}
VIRAMA, NUKTA, ANUSVARA, CANDRABINDU, VISARGA = 0x4D, 0x3C, 0x02, 0x01, 0x03
BLOCKS = (0x0900, 0x0980, 0x0B00)  # Devanagari, Bengali, Odia

# Bengali/Odia letters whose sound differs from the shared table.
SPECIAL = {"য": "j", "য়": "y", "ব": "b", "ୟ": "y", "ড়": "r", "ঢ়": "rh", "ड़": "r", "ढ़": "rh",
           "ज़": "z", "फ़": "f", "ৎ": "t", "ফ": "f"}


def _offset(ch):
    code = ord(ch)
    for start in BLOCKS:
        if start <= code < start + 0x80:
            return code - start
    return None


def romanize_word(word):
    out = []
    pending_a = False  # a consonant waiting to see whether a vowel sign follows
    i = 0
    while i < len(word):
        ch = word[i]
        pair = word[i:i + 2]
        off = _offset(ch)
        if pair in SPECIAL:
            sound, step = SPECIAL[pair], 2
        elif ch in SPECIAL:
            sound, step = SPECIAL[ch], 1
        else:
            sound, step = None, 1
        if sound is not None or (off is not None and 0x15 <= off <= 0x39):
            if pending_a:
                out.append("a")
            out.append(sound if sound is not None else CONSONANTS[off - 0x15])
            pending_a = True
            i += step
            continue
        if off is None:  # Latin letters, spaces, punctuation pass through
            if pending_a:
                out.append("a")
                pending_a = False
            out.append(ch)
        elif off in SIGNS:
            out.append(SIGNS[off])
            pending_a = False
        elif off == VIRAMA or off == NUKTA:
            pending_a = False if off == VIRAMA else pending_a
        elif off in VOWELS:
            if pending_a:
                out.append("a")
                pending_a = False
            out.append(VOWELS[off])
        elif off in (ANUSVARA, CANDRABINDU):
            if pending_a:
                out.append("a")
                pending_a = False
            out.append("n")
        elif off == VISARGA:
            out.append("h")
        i += step
    # A final consonant keeps no vowel ("रमेश" -> "Ramesh"), but a single letter does.
    if pending_a and len(out) == 1:
        out.append("a")
    word = "".join(out)
    return word.replace("ngk", "nk").replace("ngg", "ng")  # প্রিয়াঙ্কা -> Priyanka


def romanize(text):
    """Name in English letters with each word capitalised; ASCII input is returned tidied."""
    words = (text or "").split()
    return " ".join(romanize_word(w).capitalize() for w in words if romanize_word(w))
