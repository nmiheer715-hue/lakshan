"""Doctor login checks. Run: python -m unittest discover tests"""

import tempfile
import unittest
from pathlib import Path

from app import auth


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        auth.DOCTORS_FILE = Path(self.tmp.name) / "doctors.json"
        auth._sessions.clear()
        auth._failures.clear()
        auth.add_doctor("dr.test", "Dr. Test", "correct-horse", "OPD 1")

    def tearDown(self):
        self.tmp.cleanup()

    def test_password_is_hashed_not_stored(self):
        stored = auth.load_doctors()["dr.test"]["password"]
        self.assertNotIn("correct-horse", stored)
        self.assertTrue(auth.check_password("correct-horse", stored))
        self.assertFalse(auth.check_password("wrong", stored))

    def test_login_gives_session_for_that_doctor(self):
        token = auth.login("Dr.Test", "correct-horse", "1.2.3.4")
        self.assertEqual(auth.user_for(token)["name"], "Dr. Test")
        auth.logout(token)
        self.assertIsNone(auth.user_for(token))

    def test_wrong_password_and_lockout(self):
        for _ in range(auth.MAX_FAILURES):
            with self.assertRaises(ValueError):
                auth.login("dr.test", "nope", "5.6.7.8")
        with self.assertRaisesRegex(ValueError, "Too many"):
            auth.login("dr.test", "correct-horse", "5.6.7.8")
        # a different address is not locked out
        self.assertTrue(auth.login("dr.test", "correct-horse", "9.9.9.9"))

    def test_short_password_rejected(self):
        with self.assertRaises(ValueError):
            auth.add_doctor("dr.short", "Dr. Short", "1234")

    def test_cookie_round_trip(self):
        cookie = auth.session_cookie("abc123")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertEqual(auth.token_from_cookie("other=1; lakshan_session=abc123"), "abc123")

    def test_demo_accounts_only_when_no_doctors(self):
        self.assertFalse(auth.ensure_demo_doctors())  # dr.test already exists

    def test_sample_doctor_buttons(self):
        auth.save_doctors({})
        self.assertTrue(auth.ensure_demo_doctors())
        names = [a["name"] for a in auth.demo_accounts()]
        self.assertIn("Dr. Kavya Rao", names)
        self.assertEqual(auth.user_for(auth.demo_login("dr.arun"))["name"], "Dr. Arun Das")
        with self.assertRaises(ValueError):  # a real account can't be picked without a password
            auth.add_doctor("dr.real", "Dr. Real", "a-real-password")
            auth.demo_login("dr.real")

    def test_changed_demo_password_hides_button(self):
        auth.save_doctors({})
        auth.ensure_demo_doctors()
        auth.add_doctor("dr.kavya", "Dr. Kavya Rao", "a-new-private-password")
        self.assertNotIn("dr.kavya", [a["username"] for a in auth.demo_accounts()])

    def test_sample_doctors_hidden_when_demo_off(self):
        import os
        auth.save_doctors({})
        auth.ensure_demo_doctors()
        os.environ["LAKSHAN_DEMO_LOGINS"] = "0"
        try:
            self.assertEqual(auth.demo_accounts(), [])
            with self.assertRaises(ValueError):
                auth.demo_login("dr.kavya")
        finally:
            del os.environ["LAKSHAN_DEMO_LOGINS"]


if __name__ == "__main__":
    unittest.main()
