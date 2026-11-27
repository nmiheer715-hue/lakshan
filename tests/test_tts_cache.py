import unittest
from unittest import mock

from app import script, server


class TtsCacheTest(unittest.TestCase):
    def setUp(self):
        server.TTS_CACHE.clear()

    def test_fixed_question_is_made_once(self):
        question = script.TEXT["bn-IN"]["allergies"]
        with mock.patch.object(server.sarvam, "text_to_speech", return_value="AUDIO") as tts:
            first = server.speak(question, "bn-IN")
            second = server.speak(question, "bn-IN")
        self.assertEqual(first, ("AUDIO", False))
        self.assertEqual(second, ("AUDIO", True))
        self.assertEqual(tts.call_count, 1)

    def test_patient_text_is_never_kept(self):
        readback = "আপনি বললেন চার দিন ধরে জ্বর। " + script.TEXT["bn-IN"]["readback_ask"]
        with mock.patch.object(server.sarvam, "text_to_speech", return_value="AUDIO") as tts:
            server.speak(readback, "bn-IN")
            again = server.speak(readback, "bn-IN")
        self.assertEqual(again, ("AUDIO", False))
        self.assertEqual(tts.call_count, 2)
        self.assertEqual(server.TTS_CACHE, {})

    def test_same_words_in_another_language_are_separate(self):
        question = script.TEXT["hi-IN"]["allergies"]
        with mock.patch.object(server.sarvam, "text_to_speech", return_value="AUDIO") as tts:
            server.speak(question, "hi-IN")
            server.speak(question, "bn-IN")  # not Bengali wording, so not fixed for bn-IN
        self.assertEqual(tts.call_count, 2)


if __name__ == "__main__":
    unittest.main()
