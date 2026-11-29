"""Bugs found by the second and third testers (two Hindi speakers, 28 Nov)."""
import tempfile
import unittest
from pathlib import Path

from app import checks, flow, triage
from app.server import Store


class PhoneWordsTest(unittest.TestCase):
    def test_english_numbers_in_hindi_script(self):
        said = "एट फोर टू टू सिक्स नाइन फाइव सिक्स नाइन नाइन"
        self.assertEqual(triage.parse_phone(said), "8422695699")
        self.assertIsNone(checks.check("phone", "phone", said, ""))

    def test_number_that_cannot_be_a_mobile_is_asked_again(self):
        said = "एक शून्य आठ चार नौ नौ नौ आठ सात तीन।"  # 1084999873: Indian mobiles start 6 to 9
        self.assertEqual(checks.check("phone", "phone", said, ""), "hint_phone")

    def test_no_phone_is_a_fine_answer(self):
        self.assertIsNone(checks.check("phone", "phone", "फ़ोन नहीं है", "I don't have a phone, no"))


class TopicTest(unittest.TestCase):
    def test_hemorrhoids_are_a_stomach_topic_not_an_injury(self):
        answers = {"complaint": {"native": "मुझे हेमोरोइड्स हैं।", "english": "I have hemorrhoids."}}
        self.assertEqual(flow.topics(answers), ["stomach"])
        self.assertEqual(flow.topics({"complaint": {"native": "बवासीर है", "english": "I have piles"}}), ["stomach"])

    def test_chest_pain_gets_no_headache_or_stomach_questions(self):
        answers = {"complaint": {"native": "दो दिन से सीने में दर्द है और सांस फूलती है",
                                 "english": "I have been having chest pain for two days and I am out of breath"}}
        self.assertEqual(flow.topics(answers), ["chest"])
        order = flow.plan(answers)
        self.assertNotIn("head_sudden", order)
        self.assertNotIn("stomach_blood", order)
        self.assertIn("danger_chest", order)
        self.assertIn("danger_breath", order)
        self.assertEqual(flow.topics({"complaint": {"native": "বুকে ব্যথা", "english": "chest pain"}}), ["chest"])


class TokenTest(unittest.TestCase):
    def test_two_kiosks_sending_the_same_token_get_different_ones(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(Path(d) / "intakes.json")
            answers = {"complaint": {"native": "fever", "english": "fever"}}
            first = store.add("A-018", "hi-IN", answers, [])
            second = store.add("A-018", "hi-IN", answers, [])
            self.assertEqual(first["token"], "A-018")
            self.assertNotEqual(second["token"], "A-018")
            self.assertEqual(store.next_token(), f"A-{int(second['token'][2:]) + 1:03d}")

    def test_empty_token_gets_the_next_number(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(Path(d) / "intakes.json")
            expected = store.next_token()
            item = store.add("", "hi-IN", {"complaint": {"native": "x", "english": "x"}}, [])
            self.assertEqual(item["token"], expected)


if __name__ == "__main__":
    unittest.main()
