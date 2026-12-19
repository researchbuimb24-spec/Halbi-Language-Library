"""Tests for the public API, batch, async, and CLI."""

from __future__ import annotations

import asyncio
import unittest

from halbi_translate import (
    HalbiLexicon,
    HybridTranslator,
    TranslationMemory,
    TranslationResult,
    supported_languages,
    translate,
    translate_async,
    translate_batch,
    translate_batch_async,
)
from halbi_translate.cli import main as cli_main


class TestPublicAPI(unittest.TestCase):
    def test_supported_languages_contains_halbi_and_neighbors(self) -> None:
        codes = {info.code for info in supported_languages()}
        for expected in ("hlb", "hi", "en", "hne", "or", "mr"):
            self.assertIn(expected, codes)

    def test_translate_signature_and_result_fields(self) -> None:
        res = translate(
            "He went to the market.",
            source="auto",
            target="halbi",
            script="devanagari",
            dialect="bastar",
        )
        self.assertIsInstance(res, TranslationResult)
        self.assertEqual(res.text, "हुन हाट गेलो।")
        self.assertEqual(res.source_lang, "en")
        self.assertEqual(res.target_lang, "hlb")
        self.assertEqual(res.script, "devanagari")
        self.assertEqual(res.dialect, "bastar")
        self.assertGreaterEqual(res.confidence, 0.0)
        self.assertLessEqual(res.confidence, 1.0)
        self.assertIn("unverified_seed_lexicon", res.warnings)
        self.assertTrue(any(w.startswith("neural_backend_unavailable") for w in res.warnings))

    def test_translate_odia_and_latin_scripts(self) -> None:
        res_odia = translate("Hello!", source="en", target="halbi", script="odia")
        self.assertIn("ଜ", res_odia.text)
        res_latin = translate("Hello!", source="en", target="halbi", script="latin")
        self.assertIn("johaar", res_latin.text.lower())

    def test_translate_oov_is_preserved_not_invented(self) -> None:
        res = translate("quantum helicopter", source="en", target="halbi")
        self.assertIn("quantum", res.text)
        self.assertIn("helicopter", res.text)
        self.assertTrue(any(w.startswith("oov_tokens_preserved") for w in res.warnings))

    def test_translate_exact_tm_takes_priority(self) -> None:
        tm = TranslationMemory(path="nonexistent_tm_for_test.jsonl")
        tm.add(
            "Good evening friend",
            "संध्या जोहार संगवारी",
            source_lang="en",
            target_lang="hlb",
            dialect="bastar",
            verified=True,
            origin="native_test",
        )
        engine = HybridTranslator(lexicon=HalbiLexicon(), tm=tm)
        res = translate("Good evening friend", source="en", target="halbi", translator=engine)
        self.assertEqual(res.text, "संध्या जोहार संगवारी")
        self.assertEqual(res.confidence, 0.95)
        self.assertEqual(res.warnings, [])

    def test_batch_and_async_variants(self) -> None:
        inputs = ["Hello!", "How are you?"]
        batch_res = translate_batch(inputs, source="en", target="halbi")
        self.assertEqual(len(batch_res), 2)
        async_one = asyncio.run(translate_async("Hello!", source="en", target="halbi"))
        self.assertEqual(async_one.text, batch_res[0].text)
        async_many = asyncio.run(translate_batch_async(inputs, source="en", target="halbi"))
        self.assertEqual(len(async_many), 2)

    def test_cli_commands(self) -> None:
        self.assertEqual(cli_main(["translate", "Hello!", "--json"]), 0)
        self.assertEqual(cli_main(["detect", "हुन हाट गेलो।"]), 0)
        self.assertEqual(cli_main(["script", "जोहार", "--to", "odia"]), 0)
        self.assertEqual(cli_main(["languages"]), 0)


if __name__ == "__main__":
    unittest.main()
