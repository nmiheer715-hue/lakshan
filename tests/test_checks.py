"""Answers from the first real user test (patient A-018), plus fair answers that must pass."""
import unittest

from app import checks, flow, triage


def ans(text, native=None, **extra):
    return {"native": native if native is not None else text, "english": text, **extra}


class CheckTest(unittest.TestCase):
    def test_junk_from_the_first_test_is_caught(self):
        self.assertEqual(checks.check("name", "name", "Hello", "Hello"), "hint_name")
        self.assertEqual(checks.check("since", "open", "is", "is"), "hint_since")
        self.assertEqual(checks.check("severity", "open", "Hello", "Hello"), "hint_severity")
        self.assertEqual(checks.check("allergies", "open", "Okay", "Okay"), "hint_again")

    def test_fair_answers_pass(self):
        self.assertIsNone(checks.check("name", "name", "My name is Ravi Kumar", "My name is Ravi Kumar"))
        self.assertIsNone(checks.check("name", "name", "আমার নাম মালতী সরকার", "Amar naam Malati Sarkar."))
        self.assertIsNone(checks.check("since", "open", "দুই সপ্তাহ", "Two weeks"))
        self.assertIsNone(checks.check("since", "open", "कल से", "since yesterday"))
        self.assertIsNone(checks.check("severity", "open", "Seven", "Seven"))
        self.assertIsNone(checks.check("severity", "open", "7", "7"))
        self.assertIsNone(checks.check("age", "number", "20", "20"))
        self.assertIsNone(checks.check("allergies", "open", "No", "No"))
        self.assertIsNone(checks.check("meds", "open", "Paracetamol", "Paracetamol"))

    def test_age_needs_a_number(self):
        self.assertEqual(checks.check("age", "number", "Hello", "Hello"), "hint_age")

    def test_duration_found_in_complaint(self):
        text = "fever for like past 2-3 days and I've taken some paracetamol tablets"
        self.assertEqual(checks.duration_in(text), "2-3 days")
        self.assertEqual(checks.duration_in("cough for a week"), "a week")
        self.assertEqual(checks.duration_in("my head hurts"), "")


class SummaryTest(unittest.TestCase):
    def test_since_is_not_asked_when_the_complaint_says_it(self):
        answers = {"consent": ans("yes"), "complaint": ans("fever for the past 3 days")}
        order = flow.plan(answers)
        for step_id in order:
            if step_id not in ("since",):
                answers.setdefault(step_id, ans("no"))
        self.assertEqual(flow.next_step(answers)[0], None)

    def test_unclear_answers_are_shown_as_unclear(self):
        answers = {
            "complaint": ans("fever for like past 2-3 days"),
            "since": ans("is", unclear=True),
            "severity": ans("Hello", unclear=True),
            "name": ans("Hello", unclear=True),
        }
        lines = {line["label"]: line["text"] for line in triage.summary_lines(answers, [])}
        self.assertEqual(lines["Since"], "2-3 days (from complaint)")
        self.assertTrue(lines["Severity"].startswith("Unclear, please ask"))
        self.assertEqual(triage.patient_info(answers)["name"], "Name unclear")

    def test_clear_answers_are_unchanged(self):
        answers = {"complaint": ans("fever"), "since": ans("Four days"), "severity": ans("Six")}
        lines = {line["label"]: line["text"] for line in triage.summary_lines(answers, [])}
        self.assertEqual(lines["Since"], "Four days")
        self.assertEqual(lines["Severity"], "6/10")


if __name__ == "__main__":
    unittest.main()
