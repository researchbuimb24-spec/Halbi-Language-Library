"""Tests for Devanagari <-> Odia <-> Latin script conversion."""

from __future__ import annotations

import unittest

from halbi_translate.scripts import convert_script, detect_script


class TestScripts(unittest.TestCase):
    def test_detect_script(self) -> None:
        self.assertEqual(detect_script("जोहार बस्तर"), "devanagari")
        self.assertEqual(detect_script("ଜୋହାର ବସ୍ତର"), "odia")
        self.assertEqual(detect_script("johaar bastar"), "latin")

    def test_devanagari_odia_roundtrip(self) -> None:
        sample = "हुन हाट गेलो।"
        odia = convert_script(sample, target_script="odia")
        back = convert_script(odia, target_script="devanagari")
        self.assertEqual(detect_script(odia), "odia")
        self.assertEqual(back, sample)

    def test_devanagari_to_latin(self) -> None:
        self.assertEqual(convert_script("जोहार", target_script="latin"), "johaar")
        self.assertEqual(convert_script("हाट", target_script="latin"), "haat")

    def test_latin_to_devanagari(self) -> None:
        deva = convert_script("johaar", target_script="devanagari")
        self.assertEqual(detect_script(deva), "devanagari")
        self.assertIn("ज", deva)


if __name__ == "__main__":
    unittest.main()
