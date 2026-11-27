"""Tests for choosing questions from earlier answers. Run: python -m unittest discover tests"""

import unittest

from app import flow, script, triage


def ans(native, english=None):
    return {"native": native, "english": english if english is not None else native}


BASE = {"consent": ans("हाँ", "Yes"), "name": ans("x"), "phone": ans("नहीं", "No")}


class GenderAgeTests(unittest.TestCase):
    def test_gender_words(self):
        self.assertEqual(flow.gender({"gender": ans("মহিলা", "Woman")}), "female")
        self.assertEqual(flow.gender({"gender": ans("मैं पुरुष हूँ", "I am a man")}), "male")
        self.assertEqual(flow.gender({"gender": ans("पता नहीं", "Don't know")}), "")

    def test_age_from_native_digits(self):
        self.assertEqual(flow.age({"age": ans("৪৫", "")}), 45)
        self.assertEqual(flow.age({"age": ans("बावन साल", "52 years")}), 52)


class PregnancyQuestionTests(unittest.TestCase):
    def test_not_asked_of_men(self):
        answers = {**BASE, "gender": ans("पुरुष", "Man"), "age": ans("30")}
        self.assertNotIn("danger_preg", flow.plan(answers))

    def test_asked_of_women_of_childbearing_age(self):
        answers = {**BASE, "gender": ans("महिला", "Woman"), "age": ans("28")}
        self.assertIn("danger_preg", flow.plan(answers))
        self.assertIn("women_period", flow.plan(answers))

    def test_not_asked_after_fifty(self):
        answers = {**BASE, "gender": ans("महिला", "Woman"), "age": ans("62")}
        self.assertNotIn("danger_preg", flow.plan(answers))

    def test_asked_when_age_unknown(self):
        answers = {**BASE, "gender": ans("महिला", "Woman"), "age": ans("पता नहीं", "Don't know")}
        self.assertIn("danger_preg", flow.plan(answers))


class FollowUpTests(unittest.TestCase):
    def plan_for(self, native, english):
        return flow.plan({**BASE, "gender": ans("Man"), "age": ans("40"), "complaint": ans(native, english)})

    def test_fever_follow_ups(self):
        order = self.plan_for("तीन दिन से बुखार", "Fever for three days")
        self.assertLess(order.index("fever_rash"), order.index("danger_chest"))
        self.assertIn("fever_chills", order)

    def test_headache_in_bengali(self):
        order = self.plan_for("খুব মাথাব্যথা", "Bad headache")
        self.assertIn("head_sudden", order)
        self.assertIn("head_weak", order)

    def test_acute_is_not_an_injury(self):
        order = self.plan_for("x", "Acute stomach pain")
        self.assertNotIn("injury_how", order)
        self.assertIn("stomach_blood", order)

    def test_at_most_two_topics(self):
        order = self.plan_for("बुखार, खांसी, पेट दर्द", "Fever, cough and stomach pain")
        asked = [s for s in order if s.startswith(("fever_", "cough_", "stomach_"))]
        self.assertEqual(len(asked), 4)

    def test_problem_is_asked_right_after_consent(self):
        step, number, total = flow.next_step({"consent": ans("Yes")})
        self.assertEqual(step, "complaint")
        self.assertEqual(number, 2)
        step, _, _ = flow.next_step({"consent": ans("Yes"), "complaint": ans("बुखार", "Fever")})
        self.assertEqual(step, "name")

    def test_follow_ups_still_come_after_gender_and_age(self):
        order = flow.plan({**BASE, "complaint": ans("बुखार", "Fever"), "gender": ans("Woman"), "age": ans("30")})
        self.assertLess(order.index("age"), order.index("fever_rash"))

    def test_feminine_hindi_wording(self):
        texts, _ = script.texts_for("hi-IN")
        key = flow.text_key("meds", {"gender": ans("महिला")}, texts)
        self.assertEqual(key, "meds__f")
        self.assertIn("लेती", texts[key])


class FollowUpSummaryTests(unittest.TestCase):
    def test_follow_up_answers_reach_doctor_and_flags(self):
        answers = {**BASE, "complaint": ans("बुखार", "Fever"), "fever_rash": ans("हाँ", "Yes"),
                   "fever_chills": ans("नहीं", "No")}
        flags = triage.danger_flags(answers, script.STEPS)
        self.assertIn({"sign": "Fever with rash", "status": "confirmed"}, flags)
        complaint = triage.summary_lines(answers, flags, script.STEPS)[0]["text"]
        self.assertIn("Rash: yes", complaint)
        self.assertIn("Shivering: no", complaint)


if __name__ == "__main__":
    unittest.main()
