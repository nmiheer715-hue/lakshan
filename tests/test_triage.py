"""Run with:  python -m unittest discover tests"""

import unittest

from app import script, triage


def ans(native, english=None):
    return {"native": native, "english": english if english is not None else native}


class YesNoTests(unittest.TestCase):
    def test_indic_yes_with_vowel_signs(self):
        self.assertEqual(triage.yes_no("हाँ", ""), "yes")
        self.assertEqual(triage.yes_no("হ্যাঁ", ""), "yes")

    def test_no(self):
        self.assertEqual(triage.yes_no("नहीं", "No"), "no")
        self.assertEqual(triage.yes_no("না", ""), "no")

    def test_short_no_is_not_translated_to_now(self):
        self.assertEqual(triage.short_answer_english("না", "Now"), "No")
        self.assertEqual(triage.short_answer_english("হ্যাঁ", "Ha"), "Yes")
        long = "হ্যাঁ, রাতে খুব কাঁপুনি দেয়"
        self.assertEqual(triage.short_answer_english(long, "Yes, lots of shivering"), "Yes, lots of shivering")

    def test_unsure_is_unclear(self):
        self.assertEqual(triage.yes_no("पता नहीं", "I don't know"), "unclear")
        self.assertEqual(triage.yes_no("थोड़ी सी", "A little"), "unclear")


class FlagTests(unittest.TestCase):
    def test_confirmed_and_unconfirmed(self):
        answers = {
            "complaint": ans("पेट दर्द", "Stomach pain"),
            "danger_chest": ans("हाँ", "Yes"),
            "danger_breath": ans("थोड़ा", "A little"),
            "danger_bleed": ans("नहीं", "No"),
        }
        flags = {f["sign"]: f["status"] for f in triage.danger_flags(answers, script.STEPS)}
        self.assertEqual(flags["Chest pain"], "confirmed")
        self.assertEqual(flags["Trouble breathing"], "unconfirmed")
        self.assertNotIn("Heavy bleeding", flags)

    def test_keyword_in_free_text_is_flagged(self):
        answers = {"complaint": ans("বুকে চাপ লাগছে", "There is pressure in my chest")}
        flags = {f["sign"]: f["status"] for f in triage.danger_flags(answers, script.STEPS)}
        self.assertEqual(flags.get("Chest pain"), "mentioned")

    def test_mention_then_no_is_never_silently_cleared(self):
        answers = {"complaint": ans("বুকে ব্যথা নেই, শুধু জ্বর", "No chest pain, only fever"),
                   "danger_chest": ans("না", "No")}
        flags = {f["sign"]: f["status"] for f in triage.danger_flags(answers, script.STEPS)}
        self.assertEqual(flags["Chest pain"], "mentioned, then said no")  # amber for a nurse, not red

    def test_mention_without_direct_answer_stays_amber(self):
        answers = {"complaint": ans("सीने में जलन", "Burning in the chest")}
        flags = {f["sign"]: f["status"] for f in triage.danger_flags(answers, script.STEPS)}
        self.assertEqual(flags["Chest pain"], "mentioned")

    def test_bengali_breathlessness_phrase(self):
        answers = {"complaint": ans("রাতে দম আটকে আসে", "At night I feel suffocated")}
        flags = {f["sign"] for f in triage.danger_flags(answers, script.STEPS)}
        self.assertIn("Trouble breathing", flags)

    def test_blood_pressure_is_not_bleeding(self):
        answers = {"meds": ans("बीपी की गोली", "A blood pressure tablet"),
                   "allergies": ans("রক্তচাপের ওষুধ", "Blood pressure medicine")}
        flags = {f["sign"] for f in triage.danger_flags(answers, script.STEPS)}
        self.assertNotIn("Heavy bleeding", flags)

    def test_summary_has_five_lines(self):
        answers = {"complaint": ans("x", "Fever"), "severity": ans("आठ", "Eight")}
        lines = triage.summary_lines(answers, [])
        self.assertEqual(len(lines), 5)
        self.assertEqual(lines[2]["text"], "8/10")
        self.assertEqual(lines[4]["text"], "None reported")


class IdentityTests(unittest.TestCase):
    def test_phone_from_bengali_digits(self):
        self.assertEqual(triage.parse_phone("৯০০০০ ১২৩৪৫"), "9000012345")

    def test_phone_from_devanagari_with_country_code(self):
        self.assertEqual(triage.parse_phone("+९१ ९८७६५ ४३२१०"), "9876543210")

    def test_phone_said_as_hindi_words(self):
        self.assertEqual(triage.parse_phone("नौ आठ सात छः पाँच चार तीन दो एक शून्य"), "9876543210")

    def test_name_lead_in_removed(self):
        self.assertEqual(triage.clean_name("Amar naam Jharna Mondal."), "Jharna Mondal")
        self.assertEqual(triage.clean_name("मेरा नाम रमेश यादव है"), "रमेश यादव")
        self.assertEqual(triage.clean_name("আমার নাম ঝর্ণা মন্ডল।"), "ঝর্ণা মন্ডল")

    def test_doctor_sees_name_in_english_letters(self):
        self.assertEqual(triage.patient_info({"name": ans("আমার নাম ঝর্ণা মন্ডল")})["name"], "Jharna Mandal")
        self.assertEqual(triage.patient_info({"name": ans("सुनीता देवी")})["name"], "Sunita Devi")
        self.assertEqual(triage.patient_info({"name": ans("रफ़ीक", "Rafiq Sheikh")})["name"], "Rafiq Sheikh")

    def test_phone_rejects_short_or_no(self):
        self.assertEqual(triage.parse_phone("123", "no"), "")

    def test_patient_info_no_phone(self):
        info = triage.patient_info({"name": ans("रमेश", "Ramesh"), "phone": ans("नहीं", "No")})
        self.assertEqual(info["name"], "Ramesh")
        self.assertEqual(info["phone"], "")
        self.assertFalse(info["phone_said"])

    def test_patient_info_unclear_phone(self):
        info = triage.patient_info({"phone": ans("नौ आठ सात", "Nine eight seven")})
        self.assertTrue(info["phone_said"])


if __name__ == "__main__":
    unittest.main()
