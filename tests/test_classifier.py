"""Checks for the trained follow-up topic classifier. Run: python -m unittest discover tests"""

import json
import unittest
from pathlib import Path

from app import classifier, flow, script, triage

HELDOUT = json.loads((Path(__file__).parent / "heldout_symptoms.json").read_text(encoding="utf-8"))


def answers_for(text):
    return {"gender": {"native": "woman", "english": "woman"}, "complaint": {"native": text, "english": text}}


class ClassifierTests(unittest.TestCase):
    def test_romanised_phrases_without_keywords(self):
        self.assertIn("fever", classifier.topics("bukhaar aa raha hai"))
        self.assertIn("headache", classifier.topics("sar phat raha hai"))

    def test_filler_words_are_ignored(self):
        self.assertNotIn("w:है", classifier.features("बुखार है"))

    def test_heldout_accuracy_of_full_system(self):
        """Keywords + classifier must get at least 90% of never-seen phrases right."""
        right = total = 0
        for label, texts in HELDOUT.items():
            if label.startswith("_"):
                continue
            for text in texts:
                got = flow.topics(answers_for(text))
                right += (label == "none" and not got) or (label in got)
                total += 1
        self.assertGreaterEqual(right / total, 0.9, f"{right}/{total}")

    def test_model_never_raises_danger_flags(self):
        """Topic guesses only add questions; danger signs come from keywords and yes/no answers."""
        answers = answers_for("sar phat raha hai")
        self.assertEqual(triage.danger_flags(answers, script.STEPS), [])


if __name__ == "__main__":
    unittest.main()
