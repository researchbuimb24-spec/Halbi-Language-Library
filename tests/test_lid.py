"""Tests for Halbi vs neighboring Indo-Aryan language identification."""

from __future__ import annotations

import unittest

from halbi_translate.lid import detect_language, detect_language_detailed


class TestLID(unittest.TestCase):
    def test_detect_english(self) -> None:
        self.assertEqual(detect_language("Hello, how are you going to the market?"), "en")

    def test_detect_halbi_markers(self) -> None:
        res = detect_language_detailed("हुनमन हाट जसोत आसे।")
        self.assertEqual(res.language, "hlb")

    def test_detect_hindi_markers(self) -> None:
        res = detect_language_detailed("मैं कल बाज़ार गया था और बहुत अच्छा लगा।")
        self.assertEqual(res.language, "hi")

    def test_odia_script_flags_koraput_ambiguity(self) -> None:
        res = detect_language_detailed("ତୁମେ କେମିତି ଅଛ")
        self.assertTrue(res.ambiguous)
        self.assertIn("odia_script_ambiguous_with_koraput_halbi", res.warnings)


if __name__ == "__main__":
    unittest.main()
